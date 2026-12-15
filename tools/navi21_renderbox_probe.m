// Read-only Metal probe. No swizzling, driver patching or system installation.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <objc/message.h>
#include <math.h>

static NSString *const common =
    @"#include <metal_stdlib>\n"
     "using namespace metal;\n"
     "vertex float4 v(uint i [[vertex_id]]) {\n"
     "  float2 p[] = {float2(-1,-1),float2(3,-1),float2(-1,3)};\n"
     "  return float4(p[i],0,1);\n"
     "}\n"
     "fragment half4 base() { return half4(0,0.25,0.75,1); }\n"
     "half4 mix(half4 x) { return half4(0.5+0.25*x.b,0.5*x.g,0.5*x.b,1); }\n";
static NSString *const explicitFragment =
    @"fragment half4 explicit_read(float4 p [[position]], texture2d<half, access::read> t [[texture(0)]]) {\n"
     "  return mix(t.read(uint2(p.xy)));\n"
     "}\n";
static NSString *const nativeFragment =
    @"fragment half4 framebuffer_read(half4 x [[color(0)]]) { return mix(x); }\n";

static id<MTLRenderPipelineState> makePipeline(id<MTLDevice> device, id<MTLLibrary> library,
                                               NSString *fragment) {
    if (!library) return nil;
    MTLRenderPipelineDescriptor *desc = [MTLRenderPipelineDescriptor new];
    desc.vertexFunction = [library newFunctionWithName:@"v"];
    desc.fragmentFunction = [library newFunctionWithName:fragment];
    desc.colorAttachments[0].pixelFormat = MTLPixelFormatBGRA8Unorm;
    NSError *error = nil;
    id<MTLRenderPipelineState> result = [device newRenderPipelineStateWithDescriptor:desc error:&error];
    if (!result) fprintf(stderr, "%s pipeline: %s\n", fragment.UTF8String,
                         error.localizedDescription.UTF8String ?: "unknown error");
    return result;
}

static id<MTLRenderCommandEncoder> begin(id<MTLCommandBuffer> command, id<MTLTexture> target,
                                         MTLLoadAction load) {
    MTLRenderPassDescriptor *pass = [MTLRenderPassDescriptor renderPassDescriptor];
    pass.colorAttachments[0].texture = target;
    pass.colorAttachments[0].loadAction = load;
    pass.colorAttachments[0].storeAction = MTLStoreActionStore;
    return [command renderCommandEncoderWithDescriptor:pass];
}

static int render(id<MTLDevice> device, id<MTLRenderPipelineState> base,
                  id<MTLRenderPipelineState> composite, BOOL native) {
    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm
                                                                                   width:16 height:16 mipmapped:NO];
    desc.storageMode = MTLStorageModePrivate;
    desc.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
    id<MTLTexture> target = [device newTextureWithDescriptor:desc];
    id<MTLTexture> copy = native ? nil : [device newTextureWithDescriptor:desc];
    id<MTLBuffer> pixels = [device newBufferWithLength:16*256 options:MTLResourceStorageModeShared];
    id<MTLCommandBuffer> command = [[device newCommandQueue] commandBuffer];
    if (!target || (!native && !copy) || !pixels || !command) return -1;

    id<MTLRenderCommandEncoder> encoder = begin(command, target, MTLLoadActionDontCare);
    if (!encoder) return -1;
    [encoder setRenderPipelineState:base];
    [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
    [encoder endEncoding];
    if (!native) {
        id<MTLBlitCommandEncoder> blit = [command blitCommandEncoder];
        if (!blit) return -1;
        [blit copyFromTexture:target sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
                 sourceSize:MTLSizeMake(16,16,1) toTexture:copy destinationSlice:0 destinationLevel:0
          destinationOrigin:MTLOriginMake(0,0,0)];
        [blit endEncoding];
    }
    encoder = begin(command, target, MTLLoadActionLoad);
    if (!encoder) return -1;
    [encoder setRenderPipelineState:composite];
    if (copy) [encoder setFragmentTexture:copy atIndex:0];
    [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
    [encoder endEncoding];
    id<MTLBlitCommandEncoder> readback = [command blitCommandEncoder];
    if (!readback) return -1;
    [readback copyFromTexture:target sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
               sourceSize:MTLSizeMake(16,16,1) toBuffer:pixels destinationOffset:0
        destinationBytesPerRow:256 destinationBytesPerImage:4096];
    [readback endEncoding];
    [command commit];
    [command waitUntilCompleted];
    if (command.status != MTLCommandBufferStatusCompleted) {
        fprintf(stderr, "command buffer: %s\n", command.error.localizedDescription.UTF8String ?: "unknown error");
        return -1;
    }
    const unsigned char *data = pixels.contents;
    unsigned mismatches = 0;
    // Expected BGRA from half4(0.6875,0.125,0.375,1), ±1 byte for rounding.
    const int expected[4] = {96,32,175,255};
    for (unsigned y=0; y<16; y++) for (unsigned x=0; x<16; x++) {
        const unsigned char *pixel = data + y*256 + x*4;
        for (unsigned c=0; c<4; c++) if (abs((int)pixel[c]-expected[c])>1) { mismatches++; break; }
    }
    printf("%s mismatch=%u/256\n", native ? "native-framebuffer" : "explicit-copy", mismatches);
    return (int)mismatches;
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSMutableArray<id<MTLDevice>> *devices = [MTLCopyAllDevices() mutableCopy] ?: [NSMutableArray new];
        id<MTLDevice> defaultDevice = MTLCreateSystemDefaultDevice();
        if (defaultDevice && ![devices containsObject:defaultDevice]) [devices addObject:defaultDevice];
        if (argc != 2) {
            fprintf(stderr, "usage: navi21-renderbox-probe 'exact Metal device name'\nAvailable devices:\n");
            for (id<MTLDevice> device in devices)
                fprintf(stderr, "  %s (registry 0x%llx)\n", device.name.UTF8String, device.registryID);
            return 2;
        }
        NSString *wanted = @(argv[1]);
        id<MTLDevice> device = nil;
        for (id<MTLDevice> candidate in devices) if ([candidate.name isEqualToString:wanted]) {
            if (device) { fprintf(stderr, "ambiguous device name\n"); return 2; }
            device = candidate;
        }
        if (!device) { fprintf(stderr, "device unavailable: %s\n", argv[1]); return 2; }
        SEL selector = sel_registerName("isFramebufferReadSupported");
        const char *capability = "unknown";
        if ([device respondsToSelector:selector])
            capability = ((BOOL(*)(id,SEL))objc_msgSend)(device,selector) ? "yes" : "no";
        printf("device=%s registry=0x%llx framebufferRead=%s\n",
               device.name.UTF8String, device.registryID, capability);
        NSError *error = nil;
        id<MTLLibrary> explicitLibrary = [device newLibraryWithSource:[common stringByAppendingString:explicitFragment]
                                                               options:nil error:&error];
        if (!explicitLibrary) { fprintf(stderr, "explicit shader: %s\n", error.localizedDescription.UTF8String); return 3; }
        id<MTLRenderPipelineState> base = makePipeline(device, explicitLibrary, @"base");
        id<MTLRenderPipelineState> explicitPipeline = makePipeline(device, explicitLibrary, @"explicit_read");
        if (!base || !explicitPipeline) return 3;
        int reference = render(device, base, explicitPipeline, NO);
        if (reference) return 4;
        error = nil;
        id<MTLLibrary> nativeLibrary = [device newLibraryWithSource:[common stringByAppendingString:nativeFragment]
                                                             options:nil error:&error];
        if (!nativeLibrary) {
            printf("native-framebuffer unavailable: %s\n", error.localizedDescription.UTF8String ?: "compile error");
            return 0;
        }
        id<MTLRenderPipelineState> nativePipeline = makePipeline(device, nativeLibrary, @"framebuffer_read");
        if (!nativePipeline) { puts("native-framebuffer unavailable: pipeline creation"); return 0; }
        int nativeResult = render(device, base, nativePipeline, YES);
        if (nativeResult < 0) puts("native-framebuffer unavailable: execution");
        return 0; // A mismatch is a diagnostic result; explicit reference must pass.
    }
}
