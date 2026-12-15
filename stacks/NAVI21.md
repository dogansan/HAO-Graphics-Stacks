# Navi 21 on HAO Golden Gate 26B131

**Status: offline kernel-donor preflight.** This is an initial source-backed
porting record, not an installable or physically tested graphics stack. The
current HAO-X299 reference targets Radeon VII and must not be used as an RX
6800 EFI or graphics overlay. No Apple binary is redistributed here.

## What is verified offline

The locally obtained Tahoe `KDK_26.7.3_25G342.kdk` contains x86_64
executables for `AMDRadeonX6000.kext`, `AMDRadeonX6000Framebuffer.kext`,
`AMDRadeonX6000HWServices.kext`, its nested `AMDRadeonX6000HWLibs.kext`,
`AMDSupport.kext`, `AppleGraphicsDeviceControl.kext`,
`AppleGraphicsDevicePolicy.kext`, and `AppleGraphicsPowerManagement.kext`.
The accelerator, framebuffer controller and hardware-services personalities
each match PCI `1002:73bf`. The framebuffer declares a dependency on
`com.apple.AppleGraphicsDeviceControl`, which is present in this KDK.
[The sanitized machine-readable result](../evidence/navi21-kdk-25g342.json)
records the eight inspected bundles and their executable hashes.

Repeat the check against your own KDK without touching a boot disk:

```sh
python3 tools/navi21_preflight.py --kdk /path/to/KDK_26.7.3_25G342.kdk \
  > navi21-kdk-report.json
```

The JSON records each inspected bundle's ID, version, architecture and
executable SHA-256. A failure is fatal; a pass establishes only the donor
kernel inventory. The `73af` and `73a5` variants are outside this first
candidate: their matching is incomplete in the inspected donor and must be
investigated separately. There is no device-ID spoof in this repository.

## Work still needed for a bootable HAO candidate

1. Make a separate HAO `amd-navi` target and source manifest for `26B131`
   with the owner's pinned Tahoe donor. The current X299 target declares
   `amd-vega` and its EFI contains Radeon VII-specific ACPI and codeless
   patches. Record every change and keep the existing Radeon VII build intact.
2. Audit and stage the corresponding x86_64 Navi 21 Metal, OpenGL, OpenCL and
   VideoToolbox userspace modules and their dependencies from the owner's
   Apple inputs. A kernel collection that loads is not sufficient evidence
   that WindowServer can present a display or that Metal works.
3. Build and verify the Boot/System/Auxiliary kernel collections, the dyld
   cache and a recoverable test image for the exact target and donor builds.
   Record component hashes and the selected OpenCore configuration.
4. On an RX 6800/6800 XT machine, collect a **physical** cold boot, attached
   display and port map, IORegistry framebuffer/display children, Metal
   render-and-compute readback, OpenCL, sleep/wake and restart result. Test
   one change at a time against a rollback snapshot. Report the exact PCI
   revision and board. Only then can this become a qualified stack.

HurricaneX has reported a working [HAO RX 6900 XT result](https://www.insanelymac.com/forum/topic/363480-x299-installed-macos-2721-built-by-hao-patcher-under-macos-2674/),
which is a useful comparison for Navi 21. The published discussion does not
yet supply a complete source diff or pinned, reproducible RX 6800 XT recipe.
The separate NullMoth `26B123`/`25G429` path is not a test of this HAO
`26B131`/`25G342` candidate. In particular, a loaded accelerator or a
running WindowServer alone cannot prove connector output or explain a black
screen.
