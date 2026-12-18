# Z790 / RX 6800 XT: after the first Golden Gate boot

The [canonical installation line](INSTALL.md) defines the one active
sequence. This page supplies the first-boot report, offline userspace
builder and technical criteria for the still-pending GPU installer.

This page starts **after** the dedicated ADATA SU630 has received the
`26B131` image and its EFI. Dogansan reports that the 100 GiB physical
readback, APFS growth and 428-file EFI comparison passed. His
[first physical attempt](firstboot/PHYSICAL-BOOT-REPORT.md) reached an Apple
logo, then went black and rebooted. No successful boot or accelerated RX
6800 XT result has been reported. The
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
and signed **offline** from local 25G342 inputs. It has not been installed
into this image, loaded by WindowServer, or tested on dogansan's RX 6800 XT.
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

## 1. Confirm the base HAO boot on the ADATA

Keep the verified `-radvesa` EFI and Tahoe boot path available. Dogansan may
try a separately validated EFI copy without `-radvesa` first if he prefers
to probe the current normal graphics path; this still lacks the Navi 21
userspace recipe. Record which EFI was used and keep the original as the
fallback. Boot the ADATA via the firmware's one-time boot menu. If Finder
appears, run the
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

The running OS does **not** have to be Tahoe for this file-only build. The
`25G342` pin identifies the **donor files**, not the host OS. After the base
result is recorded, dogansan can stay on Golden Gate if the pinned donor
extraction, source checkout, Python 3.14, `codesign` and `otool` are
accessible there. The command below assumes his existing Tahoe work paths;
set `Z790_WORK`, `Z790_INPUTS` and the Python path to their mounted locations
if they differ on Golden Gate. The script writes only a new output directory,
not the running system or ADATA. Stop if any checked input is missing:

```sh
Z790_WORK="${Z790_WORK:-$HOME/z790-hao-work}"
Z790_INPUTS="${Z790_INPUTS:-/Volumes/HAOBUILD/z790-hao-inputs}"
Z790_PYTHON="${Z790_PYTHON:-$HOME/.local/bin/python3.14}"
Z790_EXT="$Z790_INPUTS/tahoe-extensions-25G342-26B131/payload/extensions/System/Library/Extensions"
Z790_CACHE="$Z790_INPUTS/donor-inputs-25G342-26B131/out/os-cache"
Z790_OUT="$Z790_INPUTS/navi21-userspace-25G342-z790-candidate-1"
if test -d "$Z790_EXT" && test -f "$Z790_CACHE/dyld_shared_cache_x86_64h" && \
   test -f "$Z790_CACHE/SystemVersion.plist" && test -x "$Z790_PYTHON" && \
   test ! -e "$Z790_OUT"; then
  "$Z790_PYTHON" -I "$Z790_WORK/HAO-Graphics-Stacks/tools/navi21_overlay.py" \
    --donor-extensions "$Z790_EXT" \
    --cache "$Z790_CACHE" \
    --extractor "$Z790_WORK/hao-patcher/tools/cache-dylib/cache_dylib.py" \
    --python "$Z790_PYTHON" \
    --out "$Z790_OUT"
else
  echo 'Navi 21 input or fresh output check failed; no overlay was built.'
fi
```

This produces five signed bundle trees and `manifest.json` **only** in
`Z790_OUT`. It does not install them. Send the manifest and any error text
privately; do not upload Apple-derived bundle files to the public repository.
The source checks require the same `25G342` donor and pinned HAO extractor
used for the offline candidate. A different donor build is a new variant.

Before choosing an installation method, compare that candidate with the
**actual booted System root** using the read-only
[`navi21_installed_audit.py`](../../tools/navi21_installed_audit.py):

```sh
"$Z790_PYTHON" -I "$Z790_WORK/HAO-Graphics-Stacks/tools/navi21_installed_audit.py" \
  --system-root / --overlay "$Z790_OUT" \
  > "$HOME/z790-navi21-installed-audit.json"
```

Run this only if Golden Gate reaches a shell. If it does not boot, first
identify and mount the **ADATA System volume** read-only from the Tahoe
fallback; supply that mounted System root instead of `/`. The script never
mounts or edits a volume. Send only its JSON result, not Apple-derived files.
It records the five bundle directories, compares ten candidate executable
hashes, and checks whether `libGPUCompilerImplLazy.dylib` equals the known
26B131 compiler file. A directory existing under `Extensions` does **not**
mean its cache-only executable is present. For example, a run against our
working X299 Golden Gate System found all five directories but five of the
ten candidate executables absent. That is an X299 comparison, not a result
from dogansan's Z790 image. The report proves file presence only; BootKC
attachment, visible output and shader execution still require physical tests.

## 3. Integrate the GPU stack on a recoverable test target

The maintainers must compare the **booted Z790 image's** loaded X6000
kernel members, framebuffer/display state and userspace paths with the
25G342 candidate. A full 100 GiB image rebuild is **not automatically
required**. HAO's ordinary `patch --live` refuses every path under
`System/Library/Extensions`, including these userspace bundles, because it
classifies them as installer paths. A guarded snapshot installer launched
from the running Golden Gate system could avoid a Tahoe reboot, but that
procedure has **not** been implemented or qualified on this Z790 image.
Another route is an offline patch of the ADATA from Tahoe/Recovery. Both
need a preserved bootable snapshot and exact EFI rollback. The known
file-image assembly remains the fallback if neither shorter route can be
qualified. Do not send dogansan back to Tahoe solely to build the overlay;
choose the installation route only after inspecting the first GG boot.

Either route needs a checksum-locked Navi 21 installation recipe and checks
of signatures, dependencies and the actual kernel/dyld loading paths.
Relink only the collections or cache that the measured changes require.
If the **BootKC changes**, regenerate and verify the EFI's kernel repairs,
IntelCommpage binding and HaoExec stamp against that exact new BootKC; a
userspace-only change does not by itself require a new BootKC. Keep the
currently booted base snapshot and its byte-verified EFI as the rollback
point. Do not copy the bundles into the live System volume by hand. There
is no published, verified one-command GPU installation yet.

After the chosen installation passes file, collection and EFI checks,
boot **without** `-radvesa`. Record DisplayPort connector, EDID/AppleDisplay attachment,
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
those physical gates pass. Until then this repository provides a reproducible
**base Z790 image and transfer path** and an **offline graphics candidate**, not a working
RX 6800 XT graphics stack.
