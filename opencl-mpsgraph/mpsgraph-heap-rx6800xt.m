#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <mach-o/loader.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef id<MTLHeap> HeapCreate(id, SEL, MTLHeapDescriptor *) __attribute__((ns_returns_retained));
typedef id<MTLBuffer> BufferCreate(id, SEL, NSUInteger, MTLResourceOptions, NSUInteger)
    __attribute__((ns_returns_retained));
static HeapCreate *originalHeap;
static BufferCreate *originalBuffer;
static Class fixedHeapClass;
static char fixedHeapKey;
static atomic_uint correctedBuffers;
static const uint8_t graphUUID[16] = {
    0xd4, 0xff, 0xae, 0x50, 0x02, 0xe4, 0x37, 0xfd, 0xa9, 0x65, 0x38, 0x44, 0xe1, 0x11, 0x95, 0x1a
};

static BOOL isGraphCaller(const void *caller, uintptr_t offset)
{
    Dl_info image;
    if (!dladdr(caller, &image) || !image.dli_fbase ||
        (uintptr_t)caller - (uintptr_t)image.dli_fbase != offset) return NO;
    const struct mach_header_64 *header = image.dli_fbase;
    if (header->magic != MH_MAGIC_64) return NO;
    const struct load_command *command = (const void *)(header + 1);
    for (uint32_t i = 0; i < header->ncmds; i++) {
        if (command->cmd == LC_UUID && command->cmdsize == sizeof(struct uuid_command)) {
            const struct uuid_command *uuid = (const void *)command;
            return memcmp(uuid->uuid, graphUUID, sizeof(graphUUID)) == 0;
        }
        command = (const void *)((const char *)command + command->cmdsize);
    }
    return NO;
}

static id<MTLBuffer> trialBuffer(id<MTLHeap> heap, SEL selector, NSUInteger length,
                                 MTLResourceOptions options, NSUInteger offset)
    __attribute__((ns_returns_retained));

static id<MTLBuffer> trialBuffer(id<MTLHeap> heap, SEL selector, NSUInteger length,
                                 MTLResourceOptions options, NSUInteger offset)
{
    if ((options & MTLResourceStorageModeMask) == MTLResourceStorageModeShared &&
        objc_getAssociatedObject(heap, &fixedHeapKey) &&
        isGraphCaller(__builtin_return_address(0), 0x22f6e8)) {
        options = (options & ~MTLResourceStorageModeMask) | MTLResourceStorageModePrivate;
        if (atomic_fetch_add_explicit(&correctedBuffers, 1, memory_order_relaxed) == 0) {
            fprintf(stderr, "HAO MPSGraph buffer options now match the private placement heap\n");
        }
    }
    return originalBuffer(heap, selector, length, options, offset);
}

static void markHeap(id<MTLHeap> heap)
{
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        Class cls = object_getClass(heap);
        SEL selector = @selector(newBufferWithLength:options:offset:);
        Method method = class_getInstanceMethod(cls, selector);
        if (!method) return;
        originalBuffer = (void *)method_getImplementation(method);
        if (!class_addMethod(cls, selector, (IMP)trialBuffer, method_getTypeEncoding(method))) {
            method_setImplementation(method, (IMP)trialBuffer);
        }
        fixedHeapClass = cls;
    });
    if (heap && object_getClass(heap) == fixedHeapClass) {
        objc_setAssociatedObject(heap, &fixedHeapKey, @YES, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    }
}

static id<MTLHeap> trialHeap(id<MTLDevice> device, SEL selector, MTLHeapDescriptor *descriptor)
    __attribute__((ns_returns_retained));

static id<MTLHeap> trialHeap(id<MTLDevice> device, SEL selector, MTLHeapDescriptor *descriptor)
{
    if (descriptor.type != MTLHeapTypePlacement || descriptor.storageMode != MTLStorageModeShared ||
        device.hasUnifiedMemory || ![device.name isEqualToString:@"AMD Radeon RX 6800 XT"] ||
        !isGraphCaller(__builtin_return_address(0), 0x22c06b)) {
        return originalHeap(device, selector, descriptor);
    }
    MTLHeapDescriptor *compatible = [descriptor copy];
    compatible.storageMode = MTLStorageModePrivate;
    fprintf(stderr, "HAO Radeon VII MPSGraph fused heap Shared -> Private, size=%zu\n", (size_t)compatible.size);
    id<MTLHeap> heap = originalHeap(device, selector, compatible);
    if (heap) markHeap(heap);
    return heap;
}

__attribute__((constructor))
static void installCompatibility(void)
{
    @autoreleasepool {
        // libobjc maps the driver's classes before dyld initializes its dependencies.
        // Avoid device enumeration from within the driver's own load.
        Class cls = objc_lookUpClass("GFX10_MtlDevice");
        SEL selector = @selector(newHeapWithDescriptor:);
        Method method = cls ? class_getInstanceMethod(cls, selector) : NULL;
        if (!method) {
            fprintf(stderr, "HAO MPSGraph compatibility: Radeon class unavailable at load\n");
            return;
        }
        originalHeap = (void *)method_getImplementation(method);
        if (!class_addMethod(cls, selector, (IMP)trialHeap, method_getTypeEncoding(method))) {
            method_setImplementation(method, (IMP)trialHeap);
        }
        fprintf(stderr, "HAO MPSGraph compatibility loaded on %s\n", class_getName(cls));
    }
}
