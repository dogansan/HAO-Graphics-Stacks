# Z790 / RX 6800 XT: exact offline steps

**Source/reference history only.** The [December 18 correction](BUILD-CORRECTION-20261218.md) supersedes the earlier base-first installation sequence. Do not write or boot another image until Navi 21 and CryptexFixup are integrated and verified together offline.

For the current end-to-end sequence, start with the [canonical installation
line](INSTALL.md), then use the [Z790 build path](BUILD-PATH.md) for the
exact commands and evidence.
The historical file image and physical ADATA transfer are reported complete;
the [physical boot record](firstboot/PHYSICAL-BOOT-REPORT.md) now reaches
WindowServer but not Finder. This page supplies the
offline source and hardware-reference steps, including older base-EFI audit
evidence.

These steps reproduce the **source check and base-EFI check** completed for
dogansan's ASUS ROG Maximus Z790 Dark Hero, Core i5-14600K and Gigabyte RX
6800 XT (`1002:73bf`, revision `c1`). They do not install Golden Gate or
enable Navi 21 acceleration. The source target is experimental; its first
successful physical boot has not yet been reported. Use macOS with Git, Python 3 and
`unzip`.

**Updated first-boot path:** After Steps 1–4 have generated the full local
Tahoe hardware reference, continue with the [December 16 first-boot source
and exact commands](firstboot/README.md). Steps 5–6 below document the older
Tahoe-reference base EFI and its 67/17 audit findings; they are retained as a
baseline, not the current seven-kext Golden Gate candidate.

## 1. Get the two exact source trees

Choose an empty work area. These commands create new folders and do not touch
an installed system or EFI partition:

```sh
Z790_WORK="$HOME/z790-hao-work"
mkdir -p "$Z790_WORK"
git clone https://github.com/kgp-macPro/HAO-Graphics-Stacks.git "$Z790_WORK/HAO-Graphics-Stacks"
git clone https://github.com/lythka/hao-patcher.git "$Z790_WORK/hao-patcher"
git -C "$Z790_WORK/hao-patcher" fetch origin b3367205d7244fb4289a186cb487fea3f3a40235
git -C "$Z790_WORK/hao-patcher" checkout --detach b3367205d7244fb4289a186cb487fea3f3a40235
cd "$Z790_WORK/hao-patcher"
git apply --check "$Z790_WORK/HAO-Graphics-Stacks/ports/z790-navi21/hao-source-26b131.patch"
git apply "$Z790_WORK/HAO-Graphics-Stacks/ports/z790-navi21/hao-source-26b131.patch"
```

The patch adds the `z790_navi21` target, a board-reference EFI build path,
and a nonbootable `dev-z790-bootstrap` assembly for deriving this board's
BootKC-dependent kernel repairs. It also includes a bounded cryptex image
detach retry for transient busy status 16. Dogansan's checkout, which already
had the older Z790 patch applied, uses the
[`firstboot/hao-cryptex-detach-retry.patch`](firstboot/hao-cryptex-detach-retry.patch)
incremental delta once; a fresh checkout must not apply it a second time.
It does not supply those repairs. Do not
use the X299 repair artifacts as Z790 inputs. The patch targets the pinned
HAO commit. Do not apply it to a different HAO revision without
reviewing the diff and rerunning the source checks.
The explicit fetch is required because a fresh clone of the current HAO
default branch may not contain that historical commit's tree.

## 2. Verify the public handoff and source plan

```sh
python3 "$Z790_WORK/HAO-Graphics-Stacks/tools/verify_repo.py"
cd "$Z790_WORK/hao-patcher"
python3 -I pipeline/patches.py check
python3 -I pipeline/patches.py set pipeline/profiles/z790_navi21.json
python3 -I pipeline/patches.py plan pipeline/profiles/z790_navi21.json \
  pipeline/targets/z790_navi21.json 26B131/25G342 --skip-optional caches
```

The public [reference](reference/) contains a fully sanitized config, two ACPI
AML tables and their disassemblies, the tester's `25G429` KDK inspection
report, and SHA-256 values. It is an **incomplete EFI tree** because it does
not redistribute OpenCore, kexts, drivers, resources or Apple donor files.
This source-plan command describes the inputs for a new build; dogansan's
later `final-3` image and physical ADATA transfer are recorded in the
[current build path](BUILD-PATH.md).

## 3. Prepare the locally required inputs

Dogansan can use his original, private Tahoe EFI archive as `Z790_SOURCE_EFI`.
Other testers need their **own working Tahoe EFI for the same board** and must
check every board-specific ACPI, kext, USB and PCI path. Keep this EFI private.
Set these three paths to files you have obtained locally:

```sh
Z790_SOURCE_EFI="/path/to/your/EFI"
Z790_OPENCORE="/path/to/OpenCore-1.0.5-RELEASE.zip"
Z790_APFS="/path/to/25G342/apfs_aligned.efi"
```

The OpenCore archive must have SHA-256
`2608743afe81001114a85b6fba6555edbc43813b82538e1f70220aeb0662d8be`.
The inspected Tahoe `25G342` APFS driver is Apple's **already aligned**
`usr/standalone/i386/apfs_aligned.efi` from the 25G342 *System payload*
(751,108 bytes). We did not generate it by aligning or renaming `apfs.efi`.
It must have SHA-256
`b671a487460b26bc5db0f7f3e7149d40f0c0c53a9e42930ba9081286d178162d`.
The different `AssetData/boot/Firmware/usr/standalone/i386/apfs.efi` is not
this driver; a 25G429 or OCLP-Mod aligned driver has different bytes. If you
have the 25G342 `SharedSupport.dmg` but not an unpacked System tree, the pinned
HAO source's [unpack-installer](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/pipeline/unpack/README.md)
accepts that DMG directly. It requires Python 3.14 and substantial scratch
space (about 60 GB for a full unpack); run its dry run first:

```sh
Z790_TAHOE_DMG="/path/to/25G342/SharedSupport.dmg"
Z790_UNPACK="$Z790_WORK/tahoe-25G342-unpack"
cd "$Z790_WORK/hao-patcher"
python3.14 pipeline/unpack/unpack-installer --dry-run "$Z790_TAHOE_DMG" "$Z790_UNPACK"
python3.14 pipeline/unpack/unpack-installer "$Z790_TAHOE_DMG" "$Z790_UNPACK"
Z790_APFS="$Z790_UNPACK/tree/usr/standalone/i386/apfs_aligned.efi"
shasum -a 256 "$Z790_APFS"
```

Use the full unpack only if the dry run shows enough free space and the DMG
identifies as the intended build. The generator checks both input hashes and
stops if either differs. Extract the
matching validator from that OpenCore archive:

```sh
unzip -p "$Z790_OPENCORE" Utilities/ocvalidate/ocvalidate > "$Z790_WORK/ocvalidate"
chmod 755 "$Z790_WORK/ocvalidate"
```

The published sanitized config is suitable as the **input config for this
offline check**. It contains placeholders, not boot credentials. It also
retains inherited Tahoe settings that need review before a physical boot.
In particular, its BE200-labelled PCI properties and Tahoe/OCLP wireless
entries are only reference data. The
[BE200 audit](CONFIG-AUDIT-20261216.md#be200-wi-fi-is-a-separate-golden-gate-port)
explains why this recipe does not yet provide Intel Wi-Fi on Golden Gate.

## 4. Generate the complete *local* hardware reference

```sh
python3 "$Z790_WORK/HAO-Graphics-Stacks/ports/z790-navi21/make_reference.py" \
  --source-efi "$Z790_SOURCE_EFI" \
  --config "$Z790_WORK/HAO-Graphics-Stacks/ports/z790-navi21/reference/EFI/OC/config.plist" \
  --opencore "$Z790_OPENCORE" \
  --apfs-driver "$Z790_APFS" \
  --ocvalidate "$Z790_WORK/ocvalidate" \
  --out "$Z790_WORK/hardware-reference"
```

This must report `Validated ... files`. For dogansan's inspected handoff it
reported 456 files. A different count on another EFI is not automatically a
failure; investigate missing enabled paths and the resulting manifest. The
output stays local. It is still a Tahoe hardware reference, **not** a
Darwin-27-ready HAO EFI. The script refuses A2X/NullMoth entries and never
copies alternate configurations.

## 5. Lock and build the HAO *base* EFI offline

The published HAO patch contains the checksum of our inspected private
reference. Seal the row again for your own locally generated bytes. Run these
commands only in the newly cloned HAO checkout:

```sh
cd "$Z790_WORK/hao-patcher"
Z790_ROW="pipeline/inputs/25G342/z790_navi21_reference_efi"
Z790_STAGED="store/artifacts/z790-navi21-reference-efi-20261215-sanitized-root"
python3 - "$Z790_WORK/hardware-reference/EFI" "$Z790_STAGED/EFI" <<'PY'
from pathlib import Path
import shutil
import sys
source, destination = map(Path, sys.argv[1:])
if destination.parent.exists():
    raise SystemExit('staging folder already exists; use a fresh checkout')
shutil.copytree(source, destination)
PY
python3 - "$Z790_ROW" <<'PY'
from pathlib import Path
import sys
row = Path(sys.argv[1])
lines = row.read_text().splitlines()
for index, line in enumerate(lines):
    if line.strip() and not line.lstrip().startswith('#'):
        _, path = line.split(maxsplit=1)
        lines[index] = '- ' + path
        break
else:
    raise SystemExit('reference row is missing')
row.write_text('\n'.join(lines) + '\n')
PY
python3 pipeline/lock.py seal pipeline/inputs/25G342 z790_navi21_reference_efi
python3 pipeline/stages/build-efi.py \
  --source . \
  --target pipeline/targets/z790_navi21.json \
  --opencore "$Z790_OPENCORE" \
  --reference "$Z790_STAGED" \
  --out "$Z790_WORK/base-efi" \
  --record "$Z790_WORK/base-efi.json" \
  --revision fd83bda09
"$Z790_WORK/ocvalidate" "$Z790_WORK/base-efi/EFI/OC/config.plist"
```

On our inspected inputs, the builder produced a 456-file base EFI and the
matching OpenCore 1.0.5 validator found no schema issues. The base EFI only
copies the hardware reference, replaces the OpenCore core and enables the
APFS driver. It lacks HAO's final BootKC-bound changes and must **not** be
used to boot Golden Gate.

## 6. Record the remaining blockers before an image or disk test

Run the HAO configuration audit on the local base EFI:

```sh
cd "$Z790_WORK/hao-patcher"
python3 patches/hao-opencore/src/config_reasons.py check \
  "$Z790_WORK/base-efi/EFI/OC/config.plist" \
  --kexts "$Z790_WORK/base-efi/EFI/OC/Kexts"
```

This check currently **fails as expected** on the inspected Tahoe baseline:
67 enabled public-reference elements lack target-specific reasons and 17 kext bundles lack
matching provenance or bytes. The exact count may change with another
input EFI. Review each entry, the inherited `MacPro7,1`/`Mac15,14` mix, the
stale CPU display override, Darwin-26-limited kexts and Tahoe kernel patch
bytes. Keep or remove entries based on the actual Z790 hardware and explain
every retained one. Do not bypass the audit to make an image appear ready.

The [Z790 configuration audit ledger](CONFIG-AUDIT-20261216.md) records all
67 reported public-reference elements by category, the concrete mismatches and the evidence
needed from the current Tahoe configuration. The Step 6 check is an **early
base-EFI review**: HAO's post-build `hao-opencore` step changes the config,
and the final exported EFI is checked again. A passing base check would not
replace that final audit or a physical boot test.

Dogansan reported on 16 December that his `25G342` APFS driver matched the
pin exactly, Steps 4 and 5 passed, and this expected Step 6 audit stopped the
offline build. In his base EFI the audit names the inherited board ACPI,
firmware quirks, device properties, kernel patches, kexts and NVRAM entries.
That is a **configuration review**, not an APFS or OpenCore schema failure.
`ocvalidate` does not replace it. The base EFI must not be booted as a HAO
Golden Gate EFI while this review and the final BootKC binding are open.

## 7. Obtain the remaining pinned Apple inputs locally

The build calls for a Golden Gate **IPSW**, not a 26B131
`InstallAssistant.pkg`. The exact sources and SHA-256 values are defined in
[HAO's pinned input list](https://github.com/lythka/hao/blob/b3367205d7244fb4289a186cb487fea3f3a40235/docs/inputs.md)
and `pipeline/release-classes.json` of the same checkout:

| Input | Download | SHA-256 |
| --- | --- | --- |
| Golden Gate 27.2.1 `UniversalMac_27.2.1_26B131_Restore.ipsw` | [Apple CDN](https://updates.cdn-apple.com/2026FallFCS/c202a724-db7e-4d56-917b-110aa0226507/UniversalMac_27.2.1_26B131_Restore.ipsw) | `233e85a09887579d47d0b195e7db72be7f204261059c6946f719acf6b300814f` |
| Tahoe 26.7.3 `InstallAssistant.pkg`, product `142-54128` | [Apple CDN](https://swcdn.apple.com/content/downloads/02/21/142-54128-A_OWMUBNYT6S/xlorkwl2msc8dgn34ayr8dk2jm8xka68z3/InstallAssistant.pkg) | `3d9551b7a18c1fa2f86e7002a132ec3db34d7915fa842cb1e890480b51be4ef3` |
| Tahoe 26.7.3 `Kernel_Debug_Kit_26.7.3_build_25G342.dmg` | [Dortania KDK mirror](https://github.com/dortania/KdkSupportPkg/releases/download/25G342/Kernel_Debug_Kit_26.7.3_build_25G342.dmg) or [Apple Developer downloads](https://developer.apple.com/download/all/?q=Kernel%20Debug%20Kit) | `219f27c7e039b6ab3426496e0d5852d55a31d00b3d3984d855cba04377c5dba0` |

Run `shasum -a 256 FILE` on each complete local archive before placing it
in the HAO input store. Having `SharedSupport.dmg` proves that one Tahoe
payload is available; it does not by itself prove the complete pinned
`InstallAssistant.pkg` is present. No Golden Gate KDK is required. Do not
substitute `25G429` artifacts into the `25G342` input rows.
The **Tahoe 25G342 KDK** supplies the matching Intel-capable extension
donors for HAO's kernel-collection build; the Golden Gate IPSW alone does
not replace that role.

Dogansan reported on 16 December that **all three complete archives above
are now present locally and match their pinned hashes**. The earlier missing
KDK and IPSW downloads are therefore resolved on his machine. This does not
yet fill the HAO input store: its `25G342` native, extension, boot,
DriverKit and Recovery donor trees, Golden Gate userspace, runtime and
kernel-repair artifacts are separate locked rows produced from the inputs
by HAO's [input preparation process](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/docs/inputs.md).
Review the producer and hash of every required row before `golden-run`.

The complete HAO `26B131` image also requires locally prepared and pinned
`25G342` native, extension, boot, DriverKit, Recovery and userspace inputs.
Those derived inputs are not in the public reference. The separate
[Navi 21 overlay](../../stacks/NAVI21.md) has only offline evidence. It
includes `AMDRadeonX6000GLDriver.bundle` and its companion
`ATIRadeonX6000SCLib.dylib`, in addition to the Metal, shared AMD and video
components. These are userspace bundles, not OpenCore EFI kexts. They must be
integrated and tested against the exact image; OpenGL has not been verified.
There is currently **no
verified, volume-only deployment procedure** for an internal APFS container
shared with other installations. Do not point whole-disk HAO deployment at
such a drive.

After those gates are resolved, use a recoverable dedicated target and test
in order: HAO cold boot; visible DisplayPort image and attached display/EDID;
Metal render/compute readback; restart; then HDMI, hotplug and sleep/wake.
Record exact GPU revision, build hashes, redacted logs and failures. A VM can
check generic image mechanics but cannot qualify physical Navi 21 display
output or acceleration.
