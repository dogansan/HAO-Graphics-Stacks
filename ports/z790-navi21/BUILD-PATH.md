# Z790 / RX 6800 XT: historical `final-3` build record

**Do not run the commands below for a new build or disk write.** The
[`final-3` sequence](firstboot/PHYSICAL-BOOT-REPORT.md) produced the incomplete
image that reached WindowServer and crashed. Use the [single current
guide](BUILD.md). This page preserves exact earlier commands and hashes for
audit only; its base-first, GPU-later path is superseded.

This is not a second installation route for an owner who has already written
the `final-3` image.

This is the detailed build reference for the experimental ASUS ROG Maximus
Z790 Dark Hero, i5-14600K and Gigabyte RX 6800 XT port. It records the
earlier commands and chronological producer results in
[`firstboot/INPUT-PRODUCTION.md`](firstboot/INPUT-PRODUCTION.md). The target is
Golden Gate `27.2.1 (26B131)`, using Tahoe `25G342` donor inputs and pinned
HAO Patcher `b3367205d7244fb4289a186cb487fea3f3a40235`.

The later [seven-kext EFI source](firstboot/README.md#reproduce-the-offline-first-boot-check)
adds pinned CryptexFixup 1.0.5, `-crypt_force_avx` and diagnostic `-v`.
That correction alone does not add Navi 21. The `final-3` six-kext image and
its hashes below describe the already written ADATA only; they are not a
template for rebuilding.

## Verified state and boundary

Dogansan reports that **all 25 core HAO input rows match their exact
hashes**, with zero mismatches and zero X299-bound repair inputs. The last
three rows, `kernel_repair_efi`, `kernel_repair_binding` and
`intel_commpage_abi`, were built from his measured Z790 BootKC and passed the
binding self-test. The private
reference and OpenCore 1.0.5 configuration checks passed on his Tahoe host.
HAO's staging additionally needs the KDK, firmlink tool and PatcherSupportPkg
rows. All three passed on dogansan's Tahoe host; his firmlink tool matches
the measured X299 source-built variant. See the
[bootstrap attempt record](firstboot/INPUT-PRODUCTION.md#ninth-run-build-and-record-the-nonbootable-z790-bootkc).
The subsequent staging run exposed folder rows registered through root
symlinks. Dogansan resolved all seven. His next run stopped at a transient
cryptex detach error; the bounded retry in `458c2af` passed on the next run.
He reports a complete [100 GiB bootstrap image and measured Z790 BootKC](firstboot/bootstrap-report-20261217.json).
The [repair report](firstboot/kernel-repair-report-20261218.json) pins the
three resulting rows. The final image builder rehashes them on his Tahoe host
and rechecks the repairs against the final image's own BootKC.
Dogansan reports that `build_z790_final.py --attempt final-3` completed.
The [exact final-evidence JSON he sent](firstboot/final-evidence-reported-20261218.json)
records the 100 GiB image SHA-256
`0bfe999144168dcbf3dff14daf260c9aaf0ef4cc32c68d8679eeb6020e9aacc6`,
BootKC SHA-256 `9e3a8a9ce11e3bb665dad701555c387e6131b5aa38e8fb28d6aa7b4f94f0da30`,
`binder` mode and the generated EFI hashes. The transmitted JSON itself has
SHA-256 `9ff0dbb35f12c6a6e008167a9b1632298e9de3dbf9fbc9b93c82fc96847469ba`.
Dogansan's first final-image attempt (`final-1`) completed the 100 GiB file
image through HAO's OpenCore post but stopped when the staged Z790 target had
no `platform_data`. The published target now carries the previously audited
32 OpenCore reasons and six kext inventories at the time of `final-3`. The corrected target has seven inventories, including pinned CryptexFixup. The existing checkout can be
updated with the [guarded target-data sync](firstboot/INPUT-PRODUCTION.md#final-1-z790-target-data-correction).
The public source patch and plan passed offline checks here. These are
distinct checks: neither is a boot test.

**A final file image, EFI and physical ADATA transfer are reported.
Dogansan's read-only preflight rehashed the image and backup; the physical
writer then rechecked both, wrote and read back 100 GiB, relocated GPT,
grew APFS and compared 428 installed EFI files. His first four physical
attempts reached an Apple logo, then a black screen and reboot. The subsequent
[verbose attempt](firstboot/PHYSICAL-BOOT-REPORT.md#verbose-attempt-os-cryptex-authentication-fails)
showed `Authentication error (80)` during the OS cryptex graft. The checked
CryptexFixup EFI change then cleared that error. A later boot reached
WindowServer, which aborted six times in CoreDisplay while creating a Metal
display device. No desktop or RX 6800 XT acceleration is verified yet.** See the
[sanitized transfer report](firstboot/physical-transfer-reported-20261218.json).
The first image incorrectly differs from the X299 Radeon VII build:
X299 included its Vega driver overlay before physical boot; this Z790
image has no Navi 21 userspace installation recipe and retains `-radvesa`.
It established only a partial board/OS boot. The [corrected path](BUILD-CORRECTION-20261218.md)
requires a new offline image with Navi 21 and CryptexFixup integrated before
the next physical boot. The offline overlay alone is not an installed graphics stack.
The 100 GiB bootstrap image is intentionally nonbootable. The dedicated
`/Volumes/HAOIMG` NVMe APFS volume is a **file-build workspace**. The
240.1 GB ADATA SU630 is the separate, backed-up whole-disk target. Its physical
write is reported complete; the first boot attempts failed as recorded
[here](firstboot/PHYSICAL-BOOT-REPORT.md).

## Start from a working Tahoe installation on this board

| Order | Output and check | Current instructions |
| --- | --- | --- |
| 1. Pin source and prepare a local hardware reference | HAO source at the exact commit, Z790 patch applied; complete private Tahoe EFI and matching `25G342` APFS driver checked. | [Offline Steps 1–4](STEP-BY-STEP.md#1-get-the-two-exact-source-trees). |
| 2. Prepare the seven-kext Golden Gate candidate | Sanitized config, private identity copy, locked `z790_navi21_reference_efi` row, `ocvalidate`, and 32 recorded configuration reasons. This is a build input, not a finished EFI. | [First-boot handoff](firstboot/README.md#reproduce-the-offline-first-boot-check). |
| 3. Produce the collection-independent HAO inputs | Exact Apple inputs and locally built HAO variants, verified with `check_z790_input_rows.py --hash`. A fresh machine follows the eight producer sections below in order; an already verified store does **not** repeat them. | [Producer 1](firstboot/INPUT-PRODUCTION.md#first-producer-run-on-the-tahoe-host) → [2](firstboot/INPUT-PRODUCTION.md#second-run-register-userspace-and-package-the-intel-kernel) → [3](firstboot/INPUT-PRODUCTION.md#third-run-produce-the-25g342-tahoe-donor-group) → [4](firstboot/INPUT-PRODUCTION.md#fourth-run-build-four-independent-hao-helpers) → [5](firstboot/INPUT-PRODUCTION.md#fifth-run-activate-and-register-the-five-verified-local-variants) → [6](firstboot/INPUT-PRODUCTION.md#sixth-run-obtain-the-five-builder-support-inputs-in-one-batch) → [7](firstboot/INPUT-PRODUCTION.md#seventh-run-code-identity-and-runtime-support) → [8](firstboot/INPUT-PRODUCTION.md#eighth-run-reconcile-the-two-proven-metadata-differences). |
| 4. Link a Z790 bootstrap BootKC | Nonbootable 100 GiB file image, kit and build records, BootKC SHA-256. Completed on dogansan's Tahoe host; [reported evidence](firstboot/bootstrap-report-20261217.json). | [Single guarded bootstrap command](firstboot/INPUT-PRODUCTION.md#ninth-run-build-and-record-the-nonbootable-z790-bootkc). |
| 5. Derive and register the three kernel repairs | `complete-profile`, `commpage-kext`, `build-repairs` and `repair-binding profile` used the measured Z790 collection and staged 25G342 KDK. Dogansan reports all three exact hashes and a passing binding self-test. | [Guarded producer](firstboot/produce_z790_kernel_repairs.py), [reported hashes](firstboot/kernel-repair-report-20261218.json), and [HAO recipe source](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/tools/kernel-fixes/README.md). |
| 6. Assemble and qualify the final image | Dogansan reports that `final-3` passed the 25 input rows, final BootKC binding, OpenCore configuration, EFI manifest and image hash. | [Guarded final builder](firstboot/build_z790_final.py), [reported final evidence](firstboot/final-evidence-reported-20261218.json) and [correction after `final-1`](firstboot/INPUT-PRODUCTION.md#final-1-z790-target-data-correction). The four optional cache patches were skipped. |
| 7. Physical boot and graphics | The whole ADATA transfer and exact EFI comparison are reported complete. The checked CryptexFixup EFI change cleared the initial authentication error 80. The next boot reached WindowServer, which aborted in CoreDisplay while creating a Metal device. | [Read-only installed-file audit from Tahoe](AFTER-FIRST-BOOT.md#2-build-the-navi-21-userspace-candidate-from-the-pinned-donor-files), then the [Navi 21 integration plan](../../stacks/NAVI21.md). Keep the existing EFIs as rollback; removing `-radvesa` alone does not install the missing GPU userspace recipe. |

## Rebuild from a verified store

His bootstrap and repair-producer runs completed. His `final-1` stopped in
HAO's OpenCore post; `final-3` completed the file image. The following is the
rebuild procedure for a **fresh output folder** on a Tahoe `25G429` host; it
is not another step for dogansan's completed `final-3`:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
python3 "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/sync_z790_target_data.py" \
  --hao "$HOME/z790-hao-work/hao-patcher"
df -h /Volumes/HAOIMG /Volumes/HAOBUILD
Z790_BUILD_VOLUME=/Volumes/HAOIMG Z790_SCRATCH=/Volumes/HAOBUILD \
  python3.14 -I "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/build_z790_final.py" \
  --attempt fresh-1
```

The command requires the exact pinned HAO source, published Z790 changes,
known input hashes and private reference on his Tahoe host. It checks all
staged rows, then builds a **100 GiB file image** on `/Volumes/HAOIMG`.
The only privilege request is for HAO's file-image assembler; no disk
identifier or EFI destination is accepted. Its output folder contains
`stage.log`, `kit-check.log`, `assemble.log`, `ocvalidate.log` and, on success,
`final-evidence.json`. The final evidence checks the generated EFI against
its manifest and its IntelCommpage binary against the binder's installed hash.
The ADATA SU630 remains untouched. HAO cannot resume `final-1` after the
OpenCore post began; the corrected run stages a fresh kit and file image but
reuses the verified inputs and kernel-repair rows. It requires at least
240 GiB free on `/Volumes/HAOIMG` before starting. If less is free, stop and
inspect the failed attempt before retiring it.

## Read-only ADATA write preflight on dogansan's Tahoe host

Dogansan's `final-3` is already built. Before a whole-disk write, run only
this inspection as the regular Tahoe user:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
python3 -I "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/inspect_adata_write.py"
```

The [source](firstboot/inspect_adata_write.py) checks the exact received
`final-evidence.json`, rehashes the 100 GiB image and the previously
gzip-tested ADATA backup, discovers the current **whole** ADATA SU630 by
model, SATA bus, size, sector size and existing partition layout, and checks
that the running Tahoe system, image and backup live on other physical disks.
It prints the ADATA serial only as a SHA-256 fingerprint. The two large hashes
may take time. It does not mount, unmount, erase, copy or alter any disk or EFI.
Send the complete output privately for review. A passing result is a gate for
the guarded transfer, **not** a physical boot or GPU result; the
`diskN` identifier must be rediscovered again at write time.
Dogansan reports that this check passed on his Tahoe host: the final image,
backup and EFI-related hashes matched, and the system, image, EFI and backup
were on separate physical disks from the ADATA. His copied output included an
extra `safety_checks` field not emitted by this source; the writer therefore
checks the critical files again before erasing. The raw drive serial and its
fingerprint are not published here.

## Historical `final-3` write to the dedicated ADATA

The following command documents the completed `final-3` transfer; **do not
run it for the corrected build**. Its target was dogansan's internal 240.1 GB
ADATA SU630. All six earlier ADATA partitions, including Windows and Ubuntu,
were erased. The 256 GB USB flash drive and all other internal disks were
excluded. The command rediscovered the ADATA and required its serial
fingerprint instead of relying on the earlier `disk2` number:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
sudo python3 -I "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/write_adata.py" \
  --write \
  --target-serial-sha256 '<fingerprint from the passing preflight>' \
  --erase ADATA-SU630
```

For that historical transfer, the administrator password was entered only
in the local Terminal. The
[writer source](firstboot/write_adata.py) checked the source, backup location,
current target identity and image partition table before unmounting the
ADATA. It rehashes the final image and backup before erasing the ADATA,
checks the source SHA-256 during the 100 GiB transfer, reads the
physical 100 GiB back, verifies and relocates both GPT copies to the ADATA's
full capacity, grows the APFS container and compares the installed EFI byte
for byte with the final image's EFI. The same hashes were already checked by
the read-only preflight; this command checks them again immediately before
the destructive operation and leaves the backup untouched. A failed transfer
would have stopped the physical boot test.

The transferred EFI retained the `-radvesa` baseline. The physical transfer
alone did not establish GPU acceleration. The EFI and image remain a
historical comparison and rollback point.

## Historical first physical Z790 boot

Dogansan's first four attempts reached the Apple logo, then a black screen
and reboot without verbose text. The [completed `-v` diagnostic](firstboot/PHYSICAL-BOOT-REPORT.md#verbose-attempt-os-cryptex-authentication-fails)
showed the OS cryptex authentication failure. The later checked EFI-only
CryptexFixup trial resolved that error, and WindowServer then failed in
CoreDisplay. The [single current guide](BUILD.md) supersedes that baseline
procedure. Dogansan reports that the 100 GiB physical readback, GPT
relocation, APFS growth and 428-file EFI comparison passed. The checked
CryptexFixup EFI trial cleared the OS cryptex error, but Finder was not
reached. No more `-radvesa` base boot or EFI-only GPU patch is part of the
current build line.

The chronological reports, hash investigations and superseded attempts are
retained in [the evidence log](firstboot/INPUT-PRODUCTION.md). They explain
why particular local variants were accepted; they are not additional steps
to run after a matching input row is already present.

This entire fresh-machine sequence has **not** yet been independently
replayed from an empty store. Its individual producer outputs and current
25-row inventory are dogansan's reported Tahoe-host results. A different
machine must compare its own hashes and stop on a mismatch; the table is a
route through the current sources, not a claim of a completed Z790 install.
