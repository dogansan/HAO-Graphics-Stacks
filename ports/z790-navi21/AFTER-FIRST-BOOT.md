# Z790 / RX 6800 XT: historical post-boot analysis

**Historical analysis, not an installation guide.** Dogansan has now reached
the macOS 27 desktop; use the [current post-boot plan](POST-BOOT.md) and
[single current build sequence](BUILD.md). Any live snapshot, ADATA patch or
base-first instruction below is superseded. The current offline overlay
command has moved to Step 2 of `BUILD.md`.
The later [physical RenderBox trials](RENDERBOX-TRIAL.md) restored app icons,
network/Wi-Fi menu bar graphics and the live Calendar tile on XID `11402`;
the failures described below belong to the earlier `final-3` image.

This page preserves the old `final-3` physical boot result and the technical
criteria that informed the later `navi21-2` image. It is not the current
post-boot procedure.

This page starts **after** the dedicated ADATA SU630 has received the
`26B131` image and its EFI. Dogansan reports that the 100 GiB physical
readback, APFS growth and 428-file EFI comparison passed. His
[first physical attempt](firstboot/PHYSICAL-BOOT-REPORT.md) reached an Apple
logo, then went black and rebooted. CryptexFixup cleared the earlier
authentication error, but six WindowServer reports now show a CoreDisplay
assertion while creating a Metal display device. No Finder or accelerated
RX 6800 XT result has been reported. The
[build and transfer record](BUILD-PATH.md) is the prerequisite.

## Why the first image is a base system, not a finished Navi 21 stack

The final `z790_navi21` HAO patch set selects the 26B131 kernel and general
userspace, HAO runtime, board-reference OpenCore and its BootKC-bound
repairs. It has **no Navi 21 userspace installation recipe**. The first-boot
EFI deliberately includes `-radvesa`, which disables Radeon acceleration.
The `amd-navi` target fact selects a board profile; it does not install a GPU
driver. The unmodified Tahoe extension donor role may contain AMD bundle
directories, and the 26B131 kernel collection may contain X6000 members;
neither fact establishes that the complete driver attaches or renders on
this Z790 machine.

The [five-bundle Navi 21 overlay](../../tools/navi21_overlay.py) was built
and signed **offline** from local X299 25G342 inputs. Dogansan's separate
Z790 offline build has not yet completed. No such overlay has been installed
into his image, loaded by WindowServer, or tested on his RX 6800 XT.
The [Radeon VII RenderBox workaround](../../stacks/NAVI21.md#renderbox-and-card-coverage)
is also not a Navi 21 patch. Removing `-radvesa` from the present EFI can
test the normal graphics path, but it does not add the missing userspace
bundles or prove acceleration.

This differs from the original **X299 / Radeon VII** build: its Vega driver
overlay was included in the initial physical image, and the first-boot guide
tested Metal on that card. Later RenderBox, OpenGL/OpenCL and MPSGraph fixes
were separate additions. The Z790 image instead isolates board/OS boot from
an **unfinished** Navi 21 port. It must not be presented as the same graphics
milestone as the X299 initial image.

## 1. Record the observed display failure

Keep the tested ADATA EFI and Tahoe boot path available. The [six crash
reports](firstboot/windowserver-display-failure-20261218.json) identify the
same CoreDisplay assertion. `-radvesa` disables AMD acceleration, and the
five-bundle Navi 21 userspace overlay has not been installed. The reports
alone cannot distinguish missing driver files from a display shim or connector
problem. Do the file audit in Section 2 from Tahoe before another boot or
write. If a later GPU candidate reaches Finder, run the
following **read-only** commands on Golden Gate and send the output privately.
Inspect and redact serials, addresses and display EDID before public posting.

```sh
Z790_REPORT="$HOME/z790-first-boot-26B131.txt"
{
  sw_vers
  nvram boot-args
  diskutil info /
  diskutil apfs list
  system_profiler SPDisplaysDataType
  shasum -a 256 /System/Library/PrivateFrameworks/GPUCompiler.framework/Versions/32023/Libraries/libGPUCompilerImplLazy.dylib
  kextstat | grep -E 'AMDRadeonX6000|AMDSupport|AppleGraphics|WhateverGreen' || true
  ioreg -w0 -l -rc IOAccelerator | grep -E 'IOClass|MetalPluginName|IOGLBundleName' || true
  ioreg -w0 -l -rc IOFramebuffer | grep -E 'ATY,|AppleDisplay|EDID|FramebufferStarted|IOPowerManagement' || true
} > "$Z790_REPORT" 2>&1
printf 'Saved read-only report: %s\n' "$Z790_REPORT"
```

We need the booted build (`26B131`), confirmation that the booted APFS
container is on the ADATA, visible DisplayPort output, and a report of
whether the driver/accelerator attached. A `Metal: Supported` label or a
running WindowServer alone does not establish a working display or shader
compiler. If the boot fails, photograph the last visible lines, boot Tahoe
again through its unchanged EFI, and report where it stopped. Do not rerun
the whole-disk writer to troubleshoot a boot failure.

## 2. Build the Navi 21 userspace candidate from the pinned donor files

Run the [current, complete offline command in Step 2 of
`BUILD.md`](BUILD.md#step-2-build-the-five-bundle-navi-21-candidate-on-tahoe).
The earlier PM link to this heading therefore still leads to the current
command. It builds files in scratch space only; it does not install a driver.

The Z790 extensions role may contain the `AMDShared.bundle` metadata and
resources without its executable or three AMD compiler plug-ins. The builder
extracts those four missing files from the same pinned `25G342` OS cache. If
the entire bundle shell is absent from that role, the current command uses the
bundle from the already unpacked, complete `25G342` installer and checks its
`Info.plist` against the pinned donor hash. The existing bundle is preferred
when present. It normalizes the remaining `x86_64h` GL and
`libAMDNTPlugin.dylib` headers to `x86_64`, signs nested plug-ins before their
bundle executable, and checks every AMD dynamic-library dependency after
signing, reporting all missing paths together.

This produces five signed bundle trees and `manifest.json` **only** in
the Step 2 output directory. It does not install them. Send the manifest and any error text
privately; do not upload Apple-derived bundle files to the public repository.
The source checks require the same `25G342` donor and pinned HAO extractor
used for the offline candidate. A different donor build is a new variant.

The earlier plan called for a read-only audit of the incomplete ADATA System
volume. That audit remains available as a diagnostic tool, but it is no longer
a gate in the new-image build line. A directory under `Extensions` does not
prove that its cache-only executable is installed or loaded. The current
guide requires checking the complete overlay and compiler pairing in the new
**file image** before any physical write.

## 3. Integrate the GPU stack into a new offline image

Follow the [single current build guide](BUILD.md).
The five signed bundles need a checksum-locked Tahoe extensions donor
artifact selected by the Z790 HAO recipe before the System image is sealed.
Rebuild and verify collection-dependent repair inputs if the BootKC changes,
then bind the EFI to the new final BootKC. Include CryptexFixup and
`-crypt_force_avx` from the start; remove `-radvesa`. Verify bundle files,
signatures, dependencies, collection members and the generated EFI in the
detached image before any new ADATA write. No running system is modified.
The donor-artifact producer and image binding are not yet published, so the
final builder blocks the old stock-donor recipe.

Once the new file image passes these offline checks and its guarded transfer,
record DisplayPort connector, EDID/AppleDisplay attachment,
framebuffer power state, Metal device creation, a real shader compile and
render/compute readback. A black screen with a loaded accelerator is a
failure, not proof of graphics. Qualify HDMI/hotplug, OpenGL, OpenCL and
VideoToolbox separately. If a blit passes but shader compilation fails with
`XPC_ERROR_CONNECTION_INTERRUPTED`, compare the compiler service and the
`libGPUCompilerImplLazy.dylib`/dyld-cache symbol pairing before attributing
the problem to the display connector. HurricanX's RX 6900 XT follow-up now
reports a passing shader compile, render readback and compute readback after
the Golden Gate compiler-library correction we sent him. The installed-file
hash and complete change manifest still need to be recorded before porting
that result to this Z790 image.

## 4. Decide RenderBox changes from a physical probe

After the native Metal readback works, run the
[read-only Navi 21 RenderBox probe](../../tools/navi21_renderbox_probe.m) on
the physical card. Apply a Navi-specific destination-copy workaround only
if its native framebuffer read fails and the explicit-copy path passes.
Check Dock, Settings, window dragging, video and long uptime separately.
The Radeon VII RenderBox modifications cannot be assumed correct for Navi 21.

Publish the source diff, hashes, redacted results and rollback method when
those physical gates pass. Until then this repository records the historical
base Z790 image and transfer, plus an offline graphics candidate. It does not
provide a working RX 6800 XT graphics stack.
