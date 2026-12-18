# Adapting the Z790 / Navi 21 example

The [current build](BUILD.md) records one tested offline build and one
pending physical Navi 21 boot on dogansan's machine. Its commands are **not
drop-in commands for another computer or disk**. This page identifies the
values a contributor must review. It does not certify another build or
replace a read-only disk preflight.

## Identify the kind of change

| Change from the recorded case | Required review |
| --- | --- |
| Same computer, new build/output volume | Set `--build-volume` and `--inputs-volume` (or their environment variables) for `firstboot/build_z790_final.py`; its finalizer accepts the named build folder directly under any mounted APFS build volume. A later transfer still requires a new image path and hash in its preflight. |
| Same board, CPU and GPU family, different owner | Rebuild a **private** EFI from that owner's Tahoe configuration and hardware. Recheck ACPI, BIOS, USB, GPU path, kext files and SMBIOS; regenerate the Z790 configuration audit and its lock. An identical model name alone is insufficient. |
| Different Z790 board, CPU topology or GPU | Treat this as a new hardware port. Review the HAO target, OpenCore quirks, ACPI, USB map, PCI paths, graphics device matching and firmware behavior before building. The current `z790_navi21` target is not a generic Z790 or RX 6000 target. |
| Different physical destination | Prepare a new target-specific read-only inspection and guarded transfer. Do not pass another `diskN` or model to dogansan's ADATA writer. |

## Where the values live

| Value to review | Current location | What the contributor supplies or checks |
| --- | --- | --- |
| Apple and HAO versions | `BUILD.md`; `firstboot/build_z790_final.py`, `firstboot/produce_navi21_extensions.py`, `firstboot/inspect_navi21_image.py` | The example pins Intel Tahoe host `25G429`, donor `25G342`, Golden Gate `26B131`, HAO commit `b3367205...`, and a 100 GiB image. These are **version pins**, not personal identifiers. Another build must audit its own compatible inputs before changing them. |
| Work and volume paths | `BUILD.md` command blocks; `--work`, `--build-volume`, `--inputs-volume`, `--attempt` in `firstboot/build_z790_final.py`; `firstboot/finalize_navi21_efi.py` | Set local work and APFS volume paths. The finalizer checks that its named image folder sits directly on the selected mounted APFS build volume. The disk-transfer preflight separately pins dogansan's finished image path. |
| Hardware reference and private identity | `make_reference.py`; `firstboot/make_gg_candidate.py`; `firstboot/personalize_z790_efi.py`; `firstboot/prepare_navi21_reference.py` | Use one's own booting Tahoe EFI and private SMBIOS values. Review the six/seven-kext assumption, named `cryptex-efi-trial-1` input, `dogansan.aml`, BE200 removal, GPU PCI path, USBMap, and the locked private reference row. Never publish the personalized EFI. |
| Board audit and target | `firstboot/write_z790_audit.py`; `firstboot/z790-target-audit.json`; `firstboot/sync_z790_target_data.py`; HAO `pipeline/targets/z790_navi21.json` | Re-evaluate the 32 OpenCore reasons and seven kext inventories, including BIOS 2301, NVMe ASPM paths, I226-V, USB and ACPI. The sync script and final builder check exact audit hashes; update those checks only from a new reviewed audit. |
| Navi 21 userspace overlay | `tools/navi21_overlay.py`; `firstboot/produce_navi21_extensions.py`; `evidence/navi21-z790-dogansan-offline-25g342.json` | Produce and verify one's own donor-derived manifest. The integration script checks dogansan's reported manifest and exact signed files; supplying a different `--expected-manifest-sha256` alone does not remove that check. The image audit also pins the GPU compiler hash. |
| Final image and EFI evidence | `firstboot/build_z790_final.py`; `firstboot/finalize_navi21_efi.py`; `firstboot/inspect_navi21_image.py` | Keep the image, its BootKC, repair binding, EFI manifest and installed-bundle audit together. Record the **new** image and EFI hashes; do not reuse dogansan's published result hashes for another build. |
| Destination and backup | `firstboot/inspect_navi21_adata.py`; `firstboot/write_navi21_adata.py` | The current scripts require the ADATA SU630 model, 240,057,409,536-byte size, serial fingerprint, prior two-partition layout, verified backup and exact `navi21-2` image. A different target needs its own capacity/layout rules, backup check and explicit erase selection. Keep the source image, backup and running OS off the target disk. |

Before a physical write, the adapted read-only inspection must identify one
**physical** target, exclude virtual APFS containers and every source disk,
check the finished image/EFI evidence and verified backup, and stop on any
mismatch. The transfer must repeat those checks, verify the full readback,
relocate and verify GPT for the actual destination size, expand APFS and
compare the installed EFI byte for byte. The current ADATA implementation
demonstrates that sequence only for the recorded 100 GiB image and disk.

For dogansan's ongoing test, use [BUILD.md](BUILD.md) unchanged. This page is
a map for a separate, reviewed adaptation; it is not an alternate command
sequence for his ADATA.
