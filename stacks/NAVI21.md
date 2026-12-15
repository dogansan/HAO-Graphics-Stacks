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

## X299 donor gap measured on December 15

The current X299 assembly's `x299-extensions` role contains Navi bundle
directories, but several executables are absent. A read-only comparison with
the owner's `25G342` `dyld_shared_cache_x86_64h.map` gave this
[machine-readable inventory](../evidence/navi21-userspace-location-25g342.json):

```sh
python3 tools/navi21_userspace_inventory.py \
  --extensions-root /path/to/x299-extensions/payload/extensions/System/Library/Extensions \
  --cache-map /path/to/dyld_shared_cache_x86_64h.map \
  > navi21-userspace-locations.json
```

| Navi userspace executable | X299 role | Tahoe cache map |
| --- | --- | --- |
| `AMDRadeonX6000MTLDriver` | absent | present |
| `AMDRadeonX6000Shared` | absent | present |
| `AMDShared` and its `libAMDIL902`, `libGCNASM`, `libSC` plug-ins | present | present |
| `ATIRadeonX6000SCLib.dylib` | absent | present |
| `AMDRadeonX6000GLDriver` | present (`x86_64h`) | absent |
| `AMDRadeonVADriver2` | absent | present |

These are location checks, not loader or runtime tests. The GL driver's
`x86_64h` Mach-O subtype also needs explicit compatibility review on the HAO
target. The existing [Radeon VII overlay tooling](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/radeon-opencl)
and the pinned HAO cache extractor provide a starting implementation, but
their Radeon VII hashes, paths and behavioral fixes cannot simply be copied
to Navi 21.

A local `pipeline/patches.py plan` dry run produced the same 13 recipes when
the X299 target's `facts.gpu` was changed from `amd-vega` to `amd-navi`.
That field change alone therefore adds no Navi executables to this image.

Using the pinned HAO `cache_dylib.py` (SHA-256
`f6c2f712537de58134dcdfb8d8c26362988a5252defa377b8de5a63dd8439af6`),
the four cache-only images in the table were extracted locally from the
owner's `25G342` cache. The extractor returned standalone `x86_64` Mach-O
files. Its structural checker found **zero errors other than its Ivy Bridge
instruction warnings** on each image. That checker is designed for HAO's
older Ivy Bridge target; these results do not prove that the images load on
X299. The [extraction hashes and counts](../evidence/navi21-cache-extraction-25g342.json)
are published without the Apple binaries. Signing, complete dependency
validation, HAO image assembly and physical testing remain open.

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
