# Navi 21 on HAO Golden Gate 26B131

**Z790 first desktop reached:** Dogansan reports booting the Navi 21 image
on the ADATA SU630 with visible RX 6800 XT output, Ethernet and working
System Settings. Subsequent ADATA snapshots restored Finder navigation and
the Control Center panel. The IconServices RenderBox trial plus cache recovery
restored Finder/Dock app icons, and the broader XID `11402` RenderBox trial
restored the network/Wi-Fi menu bar graphics and live Dock Calendar icon;
Liquid Glass was smooth in the initial spot test. The tester subsequently
reported Finder/Dock flicker that can persist until reboot. Follow the
[current build record](../ports/z790-navi21/BUILD.md),
[post-boot results](../ports/z790-navi21/POST-BOOT.md) and
[reported RenderBox evidence](../evidence/navi21-z790-renderbox-physical-20261219.json).
Later reported OpenCL, Metal, OpenGL and VideoToolbox tests are recorded in
the [post-boot qualification report](../evidence/navi21-z790-qualification-20261219.md).

For the proposed RX 6800 XT / Z790 physical collaboration, see the
[HAO test handoff](NAVI21-Z790-HAO-TEST.md).

**Status: physical RX 6800 XT desktop, RenderBox and GPU probe results
reported; persistent Finder/Dock flicker, later OpenCL/MPSGraph source and
long-uptime tests remain open.**
The later `navi21-2` image contains the five-bundle userspace overlay and
has reached a visible desktop. The earlier base-image failure remains in the
[physical boot history](../ports/z790-navi21/firstboot/PHYSICAL-BOOT-REPORT.md).
The reported later probes now include Metal render/compute readback, OpenCL
compilation/readback, OpenGL contexts and short VideoToolbox encode tests.
The HAO-X299 reference targets Radeon VII and must
not be used as an RX 6800 EFI or graphics overlay. No Apple binary is
redistributed here.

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

| Navi userspace executable | Local `x299-extensions` donor tree | Tahoe dyld cache map |
| --- | --- | --- |
| `AMDRadeonX6000MTLDriver` | absent | present |
| `AMDRadeonX6000Shared` | absent | present |
| `AMDShared` and its `libAMDIL902`, `libGCNASM`, `libSC` plug-ins | present | present |
| `ATIRadeonX6000SCLib.dylib` | absent | present |
| `AMDRadeonX6000GLDriver` | present (`x86_64h`) | absent |
| `AMDRadeonVADriver2` | absent | present |

These are location checks, not loader or runtime tests. In particular,
`AMDRadeonX6000GLDriver` **is present as a file** in the extensions donor;
its `absent` cache-map entry does not mean the driver is missing. Its companion
`ATIRadeonX6000SCLib.dylib` comes from the cache. The offline overlay adjusts
the GL driver's `x86_64h` Mach-O subtype, but GL loading and rendering on
the physical HAO target remain unverified. The existing [Radeon VII overlay tooling](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/radeon-opencl)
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
are published without the Apple binaries. Those extraction results precede
the bundle signing and direct AMD dependency checks recorded below.

## Offline overlay candidate

The running HAO-X299 `26B131` [SystemKC inventory](../evidence/navi21-systemkc-26b131.json)
already contains the four `AMDRadeonX6000*` kernel members plus
`AMDSupport`, `AppleGraphicsDeviceControl`, `AppleGraphicsDevicePolicy` and
`AGPM`. This is collection membership, not proof that an RX 6800 attaches.
The early BootKC is a different collection.

The [overlay source](../tools/navi21_overlay.py) builds **five local
userspace bundles** from the owner's X299 Tahoe extensions role and cache.
It copies the bundle resources, extracts the four absent binaries with the
pinned HAO extractor, checks their reconstructed links, adjusts the Tahoe GL
driver's `x86_64h` Mach-O subtype for this Intel target, signs every Mach-O
and verifies every bundle. It writes only to a new output directory:

```sh
python3.12 tools/navi21_overlay.py \
  --donor-extensions /path/to/x299-extensions/payload/extensions/System/Library/Extensions \
  --cache /path/to/25G342/os-cache \
  --extractor /path/to/hao-patcher/tools/cache-dylib/cache_dylib.py \
  --python /path/to/python3.12 \
  --out build/navi21-userspace-25g342-candidate
```

For Z790, the produced extensions role can contain the `AMDShared.bundle`
shell but lack its executable and three AMD compiler plug-ins. The same
`25G342` cache map contains all four; the overlay source extracts each
missing file from that cache and checks the signed bundle's AMD dependencies.
It also rewrites the on-disk `libAMDNTPlugin.dylib` from `x86_64h` to
`x86_64`, records both subtype corrections in the manifest, and signs
embedded plug-ins before their bundle's main executable.
If the role lacks the entire shell, pass `--amdshared-template` with the
`AMDShared.bundle` directory from the complete, same-build installer tree.
The script checks its `Info.plist` hash before using it. This is an offline
input correction, not a physical Navi 21 acceleration result.

A local offline replay with a Z790-shaped extensions role and the pinned
`25G342` OS cache completed all eight cache extractions, ten signed Mach-O
files, five bundle signature checks and eight AMD dependency checks. Its
[hash-only manifest](../evidence/navi21-z790-offline-check-25g342.json) has
SHA-256 `3a4308fd6b36dca500d0a5cc8ede7990fb874c669f9a80c6d46ff6021bc88d74`.
That replay checked the producer before dogansan built the later `navi21-2`
image from his inputs. The replay itself did not establish a bootable image.

The local build produced ten signed Mach-O files; `codesign --verify --deep
--strict` passed on all five bundles. [Output hashes and build scope](../evidence/navi21-userspace-overlay-25g342.json)
are published, while the Apple files remain in the ignored local `build/`
directory. This particular local candidate was not installed; dogansan's
separate `navi21-2` build integrated its own checked overlay and reached a
desktop. The GL and VideoToolbox components still require separate
qualification; their presence does not imply those features work.

## RenderBox and card coverage

The Radeon VII RenderBox adapter was **not part of the five-bundle Navi 21
userspace image overlay**; RenderBox was added in separate post-boot snapshots.
Its source checks for the exact `AMD Radeon VII` device name and changes how
specific Golden Gate RenderBox shaders obtain destination pixels. Its ASTC,
Weather and MPSGraph helpers also contain Radeon VII-specific guards or
behavior. Changing those strings to an RX 6800 name alone would not have
established correct rendering; the physical trials below provide the UI
evidence for the adapted RenderBox profiles.

Use the [read-only RenderBox capability probe](../tools/navi21_renderbox_probe.m)
on the physical Navi 21 card first. It compares a direct `[[color(0)]]`
fragment read with an explicit destination-texture copy, each against 256
expected BGRA pixels. It does not install a hook or run RenderBox itself.
The exact Metal device name is required:

```sh
xcrun --sdk macosx clang -arch x86_64 -mmacosx-version-min=26.0 -fobjc-arc -O2 \
  -framework Foundation -framework Metal tools/navi21_renderbox_probe.m \
  -o build/navi21-renderbox-probe
build/navi21-renderbox-probe
build/navi21-renderbox-probe 'AMD Radeon RX 6800 XT'
```

The probe compiled on our HAO X299. As a control run on our Radeon VII, it
reported `explicit-copy mismatch=0/256` and
`native-framebuffer mismatch=256/256`, with `framebufferRead=no`. This
validates the probe against the known Radeon VII behavior. On December 19,
dogansan ran the same read-only probe on the physical RX 6800 XT and reported
`framebufferRead=no`, `explicit-copy mismatch=0/256` and
`native-framebuffer mismatch=256/256`. This is evidence for testing the
destination-copy mechanism on Navi 21 and supplied the gate for the later
physical RenderBox trials. See the [post-boot record](../ports/z790-navi21/POST-BOOT.md#4-navi-21-renderbox-physical-result).

**December 19 physical follow-up:** dogansan reports that the first
`iconservicesagent`-only Navi 21 RenderBox snapshot (XID `10314`) mapped
`rbfix.dylib` SHA-256 `70faf191688ab9f4b71b869a8193a30a630115d6c1e9550e79881f3f0355ba0b`.
After the [per-user cache recovery](../ports/z790-navi21/RENDERBOX-TRIAL.md#recover-stale-iconservices-and-dock-icon-caches),
all Finder, Dock and application icons returned. The broader XID `11402`
profile then mapped its helper in `MenuBarAgent`, `Dock`, `ControlCenter`
and `iconservicesagent`. Network/Wi-Fi menu bar graphics and dropdown and
the live Dock Calendar icon appeared, while Liquid Glass rendered smoothly
in the initial spot test. A later report of persistent Finder/Dock flicker
supersedes any claim of a permanent fix. The [four installed hashes and
snapshot IDs](../evidence/navi21-z790-renderbox-physical-20261219.json) are
published. These are physical UI results on one RX 6800 XT, not a Metal
shader/render/compute benchmark or a result for another Navi 21 card.

### Recover old white Finder and Dock icons

After a Navi 21 RenderBox candidate produces **correct fresh app icons**,
older cached placeholders may still be white. For the logged-in user on
Golden Gate `26B131`, the public [IconServices/Dock cache recovery
tool](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/icon-cache)
checks that `iconservicesagent` has loaded the candidate's
`RenderBox.framework/Versions/A/rbfix.dylib`. Run its plan and then its
apply step **without `sudo`**, from the public HAO-X299 checkout:

```sh
cd "$HOME/z790-hao-work/HAO-X299" # adjust if your checkout is elsewhere
python3 -B tools/icon-cache/rebuild.py
python3 -B tools/icon-cache/rebuild.py --apply
```

It backs up only the signed-in user's `com.apple.iconservices` and
`com.apple.dock/iconcache`, restarts IconServices, Finder and Dock, and
checks that pinned Dock apps remain unchanged. Keep the printed backup
folder. If fresh icons are still white, correct the RenderBox candidate
before rebuilding caches. The [full procedure and stop conditions](../ports/z790-navi21/RENDERBOX-TRIAL.md#recover-stale-iconservices-and-dock-icon-caches)
are in the Z790 trial guide. This is a cache recovery, not a Dock reset or a
graphics-stack fix.

The [checked `25G342` PCI personalities](../evidence/navi21-pci-personalities-25g342.json)
show why the driver and RenderBox trials are separate. The common `1002:73bf`
donor personality covers the ordinary RX 6800,
RX 6800 XT and RX 6900 XT in this first candidate. The `73af` RX 6900 XT
XTXH and `73a5` RX 6950 XT need separate device-ID work. “RX 6000” also
includes other Navi families; this candidate does not cover them. Board
firmware, connector routing and EFI remain physical-system-specific even
when cards share a Navi 21 driver family.

An additional [shared Navi 21 RenderBox **source** candidate](NAVI21-SHARED-RENDERBOX.md)
now centralizes the runtime GPU check for effective `73bf`, `73af` and `73a5`
PCI IDs. It has only been staged and compiled offline. It cannot supply the
missing `73af`/`73a5` kernel binding, and it has no physical RenderBox result.
The RX 6800 XT path above remains the separately reported physical baseline.

## Work still needed after the first desktop

1. Preserve the booting ADATA image and EFI; capture the
   [read-only desktop report](../ports/z790-navi21/POST-BOOT.md#1-capture-the-live-baseline-without-modifying-the-system).
   The former base `final-3` image and its
   [CoreDisplay crashes](../ports/z790-navi21/firstboot/windowserver-display-failure-20261218.json)
   are historical; they do not describe the booting Navi 21 image.
2. The tester reports passing Metal render/compute readback, OpenCL
   compilation/readback, accelerated OpenGL contexts and VideoToolbox probe
   frame encoding on the physical RX 6800 XT. Preserve probe logs and exact
   source/build receipts for the later OpenCL and MPSGraph changes; qualify
   hotplug, sustained video work and stability separately.
3. Keep XID `11402` and the earlier snapshots as physical baselines. The
   app icons, network/Wi-Fi menu bar graphics, live Calendar tile and Liquid
   Glass now have a reported successful trial. Qualify widgets, other status
   symbols and long-uptime stability separately. Distinguish the reported
   FAT/exFAT checks from the later mounted NTFS/extFS volumes; byte-level
   NTFS/extFS read/write tests are not included. The
   [post-boot record](../ports/z790-navi21/POST-BOOT.md) separates verified
   physical observations from pending work.

## HurricanX's physical RX 6900 XT comparison

HurricanX reports HAO `26B131` on an X299 with an RX 6900 XT (`1002:73bf`).
His earlier run had an active MPSGraph Shared-heap workaround and a passing
1,024-word Metal blit readback, but shader compilation failed with
`XPC_ERROR_CONNECTION_INTERRUPTED` from `MTLCompilerService`. After the
Golden Gate compiler-library correction we sent him, his follow-up screenshot
reports **`shaderCompile: OK`**, **compute readback PASS (1,024 words)** and
**render readback PASS**. This is a material advance on physical HAO Navi 21.
The exact X299 `26B131` `libGPUCompilerImplLazy.dylib` we identified as the
matching candidate is version `32023.255.4`, 76,873,216 bytes, SHA-256
`f6f396f1de9da15ade127b54adc20a82a2d482e83453bc67a55e34919fb8b89b`.
The screenshot does not show the final installed-file hash or all file changes,
so the exact minimal fix still needs a reproducible manifest.

He also reports OpenGL contexts and renderer output through the X6000
driver, and OpenCL source compilation plus 256/256-word readback after
changing two AMDIL backend dylib Mach-O subtypes from `x86_64h` to
`x86_64` and restoring the two AMD compiler LaunchAgents. These are
hardware-reported leads, not imported files or independently reproduced
Z790 results. The `AIKernelFunction::getImpl` symbol mismatch between the
Tahoe-lineage Lazy library and Golden Gate's dyld cache led to the compiler
file comparison and the matching `26B131` candidate above. The successful
follow-up is evidence for that route, but it does not yet validate the Z790
image or isolate every change HurricanX made. The [HAO discussion](https://www.insanelymac.com/forum/topic/363480-x299-installed-macos-2721-built-by-hao-patcher-under-macos-2674/)
does not yet supply a complete source diff or pinned, reproducible RX 6800
XT recipe for this port.

The separate NullMoth `26B123`/`25G429` path is not a test of this HAO
`26B131`/`25G342` candidate. A loaded accelerator or a running WindowServer
alone cannot prove connector output or explain a black screen.
