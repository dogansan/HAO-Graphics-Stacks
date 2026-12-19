# Navi 23 `1002:73ff` on HAO Golden Gate `26B131`

**Status: offline donor and source candidate; no physical HAO result.** This
first candidate is for an *effective* PCI ID `1002:73ff`, commonly found on
RX 6600/6600 XT cards. It does not cover `73ef`, other Navi 23 IDs or every
retail card sold under those names. Record the card's original ID, revision
and any OpenCore device-property spoof before testing. No Z790 EFI, Apple
binary or installable graphics driver is distributed here.

The locally inspected Tahoe `25G342` KDK has x86_64 executables and a
`73ff` personality in `AMDRadeonX6000.kext`,
`AMDRadeonX6000Framebuffer.kext` and `AMDRadeonX6000HWServices.kext`.
The [read-only report](../evidence/amd-navi23-polaris-kdk-25g342.json)
includes dependency and executable hashes. This proves donor membership,
not an attached display or GPU acceleration.
The separate [PCI-binding audit](../docs/AMD-KERNEL-PCI-BINDING.md) also
checks the exact Navi 23 accelerator, framebuffer and hardware-service
personalities for `73ff`; no new plist match edit is needed for that ID.

## Repeat the donor and userspace checks

Run the preflight against your own matching KDK before building. It reads
the KDK and prints a JSON report; it changes no installed files:

```sh
python3 tools/amd_family_preflight.py \
  --kdk /path/to/KDK_26.7.3_25G342.kdk \
  --family navi23 --device-id 73ff > navi23-kdk-report.json
```

Navi 23 is in Apple's X6000 family. The offline five-bundle builder can
produce a **Navi 23 userspace candidate** from owner-supplied `25G342`
extensions and the matching x86_64h dyld cache. Its `--gpu navi23-73ff`
switch records the correct target in the manifest; the default Navi 21 path
remains unchanged. The same pinned extractor and local signing checks apply.
Use the [Z790 Navi 21 donor instructions](NAVI21.md#offline-five-bundle-userspace-candidate)
to locate each input, but do not copy the Z790 EFI or image to another board.

```sh
python3.12 tools/navi21_overlay.py --gpu navi23-73ff \
  --donor-extensions /path/to/25G342/System/Library/Extensions \
  --cache /path/to/25G342/os-cache \
  --extractor /path/to/pinned/hao-patcher/tools/cache-dylib/cache_dylib.py \
  --python /path/to/python3.12 \
  --out /path/to/new/navi23-userspace-candidate
```

The builder creates local Apple-derived output and a file-hash manifest. A
local run against the pinned `25G342` donor completed; its
[offline manifest](../evidence/navi23-73ff-userspace-offline-25g342.json)
records the extracted images, subtype corrections, signatures and AMD
dependencies without distributing Apple binaries. A
successful offline build does **not** link the Navi 23 kernel collection,
prove that Golden Gate loads the accelerator, or qualify Metal, OpenGL or
VideoToolbox. Any HAO image and EFI must be built and checked for the target
machine. The separate [Z790 build](../ports/z790-navi21/BUILD.md) is a
reference for workflow, not a universal installer.

## RenderBox source candidate

The separate `navi23-73ff` staging variant reuses the X299 destination-copy
*source* with a fail-closed PCI guard. It follows the Metal device's
`registryID` to an `IOPCIDevice`, then activates only for AMD vendor `1002`
and effective device `73ff`. The existing RX 6800 XT and shared Navi 21
staging results are unchanged. The generated source and hashes are written
to a new work directory; no system volume is changed:

```sh
python3 tools/stage_amd_family_renderbox.py \
  --x299 /path/to/HAO-X299 \
  --variant navi23-73ff --profile iconservices \
  --output /path/to/new/navi23-iconservices-source
```

The [source staging record](../evidence/navi23-73ff-renderbox-source.json)
records the exact X299 inputs and resulting source hashes. The generated
source compiled locally for x86_64; its drawing behavior remains untested.

On an accelerated, recoverable `26B131` installation, first run the
[read-only framebuffer probe](../tools/navi21_renderbox_probe.m) with the
card's **exact Metal device name**. Its file name is historical; the probe
itself accepts any Metal device name. Record `framebufferRead`, explicit-copy
and native readback. Only then consider building the local RenderBox overlay
from matching Golden Gate cache and resources. The
[two-stage IconServices/status method](NAVI21-SHARED-RENDERBOX.md#stage-a-local-candidate)
is a test template, not proof it will draw correctly on Navi 23. Keep
`WindowServer` and System Settings outside the first trial, use a separate
APFS test snapshot, and retain a bootable fallback. Do not copy the RX 6800 XT
RenderBox binary or hashes.

**Open checks:** physical connector output and GPU attach; Metal shader,
render/compute readback; OpenGL/OpenCL/VideoToolbox; RenderBox icons and
status UI; sleep/wake, hotplug and long-uptime stability.
