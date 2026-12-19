#import <Metal/Metal.h>

/* A failed IORegistry lookup leaves the experimental adapter inactive. */
BOOL HAOAMDDeviceAllowed(id<MTLDevice> device);
