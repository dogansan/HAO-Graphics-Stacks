# Z790 / RX 6800 XT: HAO Golden Gate build

This is the **single current installation sequence** for the ASUS ROG Maximus
Z790 Dark Hero, i5-14600K and Gigabyte RX 6800 XT (`1002:73bf`, revision
`c1`). Target macOS is Golden Gate `27.2.1 (26B131)`; the Intel Tahoe donor is
`25G342`; HAO Patcher is pinned to
`b3367205d7244fb4289a186cb487fea3f3a40235`. Hardware-specific ACPI,
USB, PCI paths, EFI identity and firmware settings must be checked again for
another machine.

**Current stop:** only Step 2 below is ready for dogansan to run now. No new
image, disk write or Golden Gate boot is requested. Steps 3–5 need a checked
implementation and host result before they become executable instructions.
The earlier `final-3` image and its corrected CryptexFixup EFI reached
WindowServer, which aborted in CoreDisplay. That image lacks the Navi 21
userspace overlay and retains `-radvesa`; it is historical evidence, not a
starting point to patch or boot again.

## The one build line

| Step | State | Required output before continuing |
| --- | --- | --- |
| 1. Pin source, Apple inputs and private Z790 EFI | **Reported complete** on dogansan's Tahoe host. Preserve these inputs. | HAO input rows checked, private seven-kext reference with CryptexFixup 1.0.5, `-crypt_force_avx` and `-v`; dedicated ADATA backup verified. |
| 2. Build Navi 21 userspace offline | **Ready now.** Local Z790-shaped replay passed; dogansan's own result is pending. | Five signed bundles, `manifest.json`, eight reconstructed cache files, ten signed Mach-O files and complete AMD dependency closure. No installed system changes. |
| 3. Bind the overlay into HAO's Tahoe extensions input | **Implementation pending.** Do not reuse the stock row under a new name. | New source-identified, checksum-locked donor artifact selected by the Z790 recipe; staged five-bundle hashes and X6000 collection membership checked. |
| 4. Assemble a new 100 GiB file image and matching EFI | **Blocked by Step 3.** | Rebuilt BootKC and its three dependent repair inputs where affected; final EFI bound to that BootKC, with CryptexFixup and without `-radvesa`; installed files, signatures, compiler pairing, EFI and image hashes checked offline. |
| 5. Transfer and boot on the dedicated ADATA SU630 | **Blocked by Step 4.** | New image-specific read-only target preflight, guarded whole-disk write and readback, GPT/APFS/EFI verification, then one physical boot through the firmware picker. |
| 6. Qualify Navi 21 on the physical card | **Not yet tested.** | Visible Finder and DisplayPort output; attached display/framebuffer, Metal shader compile plus render/compute readback; OpenGL, OpenCL, VideoToolbox, RenderBox, hotplug and stability reported separately. |

This table is the gate order. A successful intermediate command does not
authorize the next disk operation. The initial X299 Radeon VII image included
its Vega overlay **before** its physical boot; this Z790 line now follows the
same ordering. The Navi 21 binaries are still an offline candidate until
the new image is built and tested.

## Step 1: retain the verified Tahoe inputs

Dogansan reports that his 26B131 IPSW, 25G342 installer and matching KDK
passed their published SHA-256 pins; the HAO input inventory reached 25/25
core rows with zero mismatches; his private Z790 EFI passed OpenCore 1.0.5
`ocvalidate`; the ADATA backup was gzip-tested and hashed. The old 100 GiB
image, its BootKC and its ADATA transfer also have recorded hashes, but **do
not** become inputs to the corrected graphics image by assumption.

For a fresh machine, the [hardware/source reference](STEP-BY-STEP.md),
[Tahoe-host input producer record](firstboot/INPUT-PRODUCTION.md) and
[seven-kext EFI handoff](firstboot/README.md) identify these inputs and their
provenance. Those pages include earlier failed and superseded attempts; they
are evidence, not an alternative run order. A fresh end-to-end reproduction
remains unqualified until Steps 3–5 have executable, checked producers.

## Step 2: build the five-bundle Navi 21 candidate on Tahoe

Run the following in dogansan's **working Tahoe Terminal**. It reads his
already verified local files, writes only a new scratch output directory on
`HAOBUILD`, and stops if `candidate-1` already exists. The `AMDShared.bundle`
shell is selected from the extensions role or from the complete same-build
installer extraction. The script pins its metadata, reconstructs four absent
AMDShared executables from the `25G342` OS cache, normalizes the two recorded
Mach-O subtypes, signs nested libraries before bundle executables and checks
AMD dependencies.

```zsh
(
set -e
Z790_WORK="$HOME/z790-hao-work"
Z790_INPUTS="/Volumes/HAOBUILD/z790-hao-inputs"
Z790_PYTHON="$HOME/.local/bin/python3.14"

git -C "$Z790_WORK/HAO-Graphics-Stacks" pull --ff-only

Z790_EXT="$Z790_INPUTS/tahoe-extensions-25G342-26B131/payload/extensions/System/Library/Extensions"
Z790_CACHE="$Z790_INPUTS/donor-inputs-25G342-26B131/out/os-cache"
Z790_OUT="$Z790_INPUTS/navi21-userspace-25G342-z790-candidate-1"
Z790_EXTRA=()
if test ! -f "$Z790_EXT/AMDShared.bundle/Contents/Info.plist"; then
  Z790_AMD_TEMPLATE="$Z790_INPUTS/tahoe-25G342-unpack/tree/System/Library/Extensions/AMDShared.bundle"
  if test ! -f "$Z790_AMD_TEMPLATE/Contents/Info.plist"; then
    Z790_AMD_TEMPLATE="$Z790_WORK/tahoe-25G342-unpack/tree/System/Library/Extensions/AMDShared.bundle"
  fi
  test -f "$Z790_AMD_TEMPLATE/Contents/Info.plist" || {
    echo "AMDShared.bundle shell not found in either 25G342 unpack location."
    exit 1
  }
  Z790_EXTRA=(--amdshared-template "$Z790_AMD_TEMPLATE")
fi

test -d "$Z790_EXT"
test -f "$Z790_CACHE/dyld_shared_cache_x86_64h"
test -f "$Z790_CACHE/SystemVersion.plist"
test -x "$Z790_PYTHON"
test ! -e "$Z790_OUT"

"$Z790_PYTHON" -I "$Z790_WORK/HAO-Graphics-Stacks/tools/navi21_overlay.py" \
  --donor-extensions "$Z790_EXT" \
  "${Z790_EXTRA[@]}" \
  --cache "$Z790_CACHE" \
  --extractor "$Z790_WORK/hao-patcher/tools/cache-dylib/cache_dylib.py" \
  --python "$Z790_PYTHON" \
  --out "$Z790_OUT"

shasum -a 256 "$Z790_OUT/manifest.json"
cat "$Z790_OUT/manifest.json"
)
```

Send the full output and the small `manifest.json` text. Do not publish or
transfer the Apple-derived bundle files. The [local Z790-shaped replay
manifest](../../evidence/navi21-z790-offline-check-25g342.json) proves the
producer completed against our pinned local donor; dogansan's own manifest
must be checked separately. Neither result proves the RX 6800 XT works on
Golden Gate.

## Steps 3–5: required implementation before another ADATA write

The public source does **not yet** provide a checked producer that replaces
the stock Tahoe extensions row with the five signed bundles and selects it
in the Z790 HAO recipe. Implement and verify that producer first. Then run
the new image build through BootKC-dependent repairs and bind the final EFI
to the measured new BootKC. The final image must contain CryptexFixup 1.0.5,
`-crypt_force_avx`, `-v` and no `-radvesa` from creation. Check the installed
bundle hashes against Step 2 and audit all expected AMD files, code
signatures, compiler-library pairing and EFI paths in the **file image**.

The historical `final-3` builder now rejects the stock graphics row and the
old ADATA writer is disabled. Publish a new, image-hash-bound read-only
preflight and guarded writer only after the new image passes. The target is
the dedicated **240.1 GB ADATA SU630 SATA SSD**, identified again by model,
capacity and serial fingerprint immediately before a full-disk erase. The
`diskN` number is not stable. The working Tahoe and Samsung boot drives are
not targets. Do not infer safety from the previous `final-3` readback.

## Step 6: physical graphics qualification

Only after the new image and its bound EFI pass the offline checks and
physical transfer should the tester boot the ADATA through the one-time
firmware picker. Record the exact booted build and EFI config hash. Visible
Finder and DisplayPort output are the first gate, followed by IORegistry
display attachment, real Metal shader compilation and render/compute
readback. Then test OpenGL, OpenCL, VideoToolbox, RenderBox, HDMI/hotplug and
long uptime individually. HurricanX's RX 6900 XT shader/compiler findings
and the X299 Radeon VII RenderBox fixes are reference evidence, not automatic
Z790 patches.

## Earlier records

The [first physical boot report](firstboot/PHYSICAL-BOOT-REPORT.md),
[`final-3` image evidence](firstboot/final-evidence-reported-20261218.json),
[ADATA transfer record](firstboot/physical-transfer-reported-20261218.json),
[cryptex trial](firstboot/CRYPTEX-EFI-TRIAL.md) and
[December 18 correction rationale](BUILD-CORRECTION-20261218.md) explain the
path to this version. [BUILD-PATH.md](BUILD-PATH.md),
[STEP-BY-STEP.md](STEP-BY-STEP.md) and [AFTER-FIRST-BOOT.md](AFTER-FIRST-BOOT.md)
are earlier records. Keep their hashes and failed attempts for audit, but
use **this** file for the next action and build order.
