#import "Navi21DeviceGuard.h"
#import <IOKit/IOKitLib.h>
#include <stdint.h>

static BOOL readPCIWord(io_registry_entry_t entry, CFStringRef key, uint32_t *result) {
    CFTypeRef value = IORegistryEntryCreateCFProperty(entry, key, kCFAllocatorDefault, 0);
    BOOL found = value && CFGetTypeID(value) == CFDataGetTypeID() &&
                 CFDataGetLength((CFDataRef)value) >= 4;
    if (found) {
        const UInt8 *bytes = CFDataGetBytePtr((CFDataRef)value);
        *result = (uint32_t)bytes[0] | ((uint32_t)bytes[1] << 8) |
                  ((uint32_t)bytes[2] << 16) | ((uint32_t)bytes[3] << 24);
    }
    if (value) CFRelease(value);
    return found;
}

BOOL HAONavi21DeviceAllowed(id<MTLDevice> device) {
    if (!device || !device.registryID) return NO;
    CFMutableDictionaryRef matching = IORegistryEntryIDMatching(device.registryID);
    if (!matching) return NO;
    io_registry_entry_t entry = IOServiceGetMatchingService(kIOMainPortDefault, matching);
    for (unsigned depth = 0; entry && depth < 32; ++depth) {
        if (IOObjectConformsTo(entry, "IOPCIDevice")) {
            uint32_t vendor = 0, product = 0;
            BOOL identified = readPCIWord(entry, CFSTR("vendor-id"), &vendor) &&
                              readPCIWord(entry, CFSTR("device-id"), &product);
            IOObjectRelease(entry);
            if (!identified || vendor != 0x1002) return NO;
            /* Central Navi 21 allowlist. It does not make an unsupported ID bind. */
            return product == 0x73bf || product == 0x73af || product == 0x73a5;
        }
        io_registry_entry_t parent = IO_OBJECT_NULL;
        kern_return_t result = IORegistryEntryGetParentEntry(entry, kIOServicePlane, &parent);
        IOObjectRelease(entry);
        entry = result == KERN_SUCCESS ? parent : IO_OBJECT_NULL;
    }
    if (entry) IOObjectRelease(entry);
    return NO;
}
