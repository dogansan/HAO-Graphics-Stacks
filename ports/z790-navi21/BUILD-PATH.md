# Z790 / RX 6800 XT: current HAO build path

This is the entry point for the experimental ASUS ROG Maximus Z790 Dark Hero,
i5-14600K and Gigabyte RX 6800 XT port. It separates the **commands to use
now** from the chronological producer results in
[`firstboot/INPUT-PRODUCTION.md`](firstboot/INPUT-PRODUCTION.md). The target is
Golden Gate `27.2.1 (26B131)`, using Tahoe `25G342` donor inputs and pinned
HAO Patcher `b3367205d7244fb4289a186cb487fea3f3a40235`.

## Verified state and boundary

Dogansan reports that **22 of 25 core HAO input rows match their exact
hashes**, with zero mismatches and zero X299-bound repair inputs. The three
missing rows are `kernel_repair_efi`, `kernel_repair_binding` and
`intel_commpage_abi`; they require a measured Z790 BootKC. The private
reference and OpenCore 1.0.5 configuration checks passed on his Tahoe host.
HAO's staging additionally needs the KDK, firmlink tool and PatcherSupportPkg
rows. All three passed on dogansan's Tahoe host; his firmlink tool matches
the measured X299 source-built variant. See the
[bootstrap attempt record](firstboot/INPUT-PRODUCTION.md#ninth-run-build-and-record-the-nonbootable-z790-bootkc).
The subsequent staging run exposed folder rows registered through root
symlinks. Dogansan resolved all seven. His next run stopped at a transient
cryptex detach error; the bounded retry in `458c2af` passed on the next run.
He reports a complete [100 GiB bootstrap image and measured Z790 BootKC](firstboot/bootstrap-report-20261217.json).
The [next producer](firstboot/produce_z790_kernel_repairs.py) rechecks those
files on his Tahoe host before building the three collection-bound repairs.
The public source patch and plan passed offline checks here. These are
distinct checks: neither is a boot test.

**The Z790 bootstrap BootKC is reported and hash-pinned; no bootable final
image, final EFI, physical desktop or RX 6800 XT acceleration is verified yet.**
The 100 GiB bootstrap image is intentionally nonbootable. The dedicated
`/Volumes/HAOIMG` NVMe APFS volume is a **file-build workspace**. The
240.1 GB ADATA SU630 is the separate, backed-up *future* whole-disk target;
no command in the current path writes it.

## Start from a working Tahoe installation on this board

| Order | Output and check | Current instructions |
| --- | --- | --- |
| 1. Pin source and prepare a local hardware reference | HAO source at the exact commit, Z790 patch applied; complete private Tahoe EFI and matching `25G342` APFS driver checked. | [Offline Steps 1–4](STEP-BY-STEP.md#1-get-the-two-exact-source-trees). |
| 2. Prepare the six-kext Golden Gate candidate | Sanitized config, private identity copy, locked `z790_navi21_reference_efi` row, `ocvalidate`, and 32 recorded configuration reasons. This is a build input, not a finished EFI. | [First-boot handoff](firstboot/README.md#reproduce-the-offline-first-boot-check). |
| 3. Produce the collection-independent HAO inputs | Exact Apple inputs and locally built HAO variants, verified with `check_z790_input_rows.py --hash`. A fresh machine follows the eight producer sections below in order; an already verified store does **not** repeat them. | [Producer 1](firstboot/INPUT-PRODUCTION.md#first-producer-run-on-the-tahoe-host) → [2](firstboot/INPUT-PRODUCTION.md#second-run-register-userspace-and-package-the-intel-kernel) → [3](firstboot/INPUT-PRODUCTION.md#third-run-produce-the-25g342-tahoe-donor-group) → [4](firstboot/INPUT-PRODUCTION.md#fourth-run-build-four-independent-hao-helpers) → [5](firstboot/INPUT-PRODUCTION.md#fifth-run-activate-and-register-the-five-verified-local-variants) → [6](firstboot/INPUT-PRODUCTION.md#sixth-run-obtain-the-five-builder-support-inputs-in-one-batch) → [7](firstboot/INPUT-PRODUCTION.md#seventh-run-code-identity-and-runtime-support) → [8](firstboot/INPUT-PRODUCTION.md#eighth-run-reconcile-the-two-proven-metadata-differences). |
| 4. Link a Z790 bootstrap BootKC | Nonbootable 100 GiB file image, kit and build records, BootKC SHA-256. Completed on dogansan's Tahoe host; [reported evidence](firstboot/bootstrap-report-20261217.json). | [Single guarded bootstrap command](firstboot/INPUT-PRODUCTION.md#ninth-run-build-and-record-the-nonbootable-z790-bootkc). |
| 5. Derive and register the three kernel repairs | `complete-profile`, `commpage-kext`, `build-repairs` and `repair-binding profile` use the measured Z790 collection and staged 25G342 KDK. This is dogansan's **current next step**. | [Guarded single-run producer](firstboot/produce_z790_kernel_repairs.py) and [HAO recipe source](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/tools/kernel-fixes/README.md). No Z790 repair output has been reported yet. |
| 6. Assemble and qualify the final image | All 25 rows checked; image's own BootKC bound to repairs; image-generated EFI validated and compared byte for byte with any installed EFI. | [Build order and gates](firstboot/INPUT-PRODUCTION.md#the-build-order). The published [`build_z790_image_only.sh`](firstboot/build_z790_image_only.sh) accepts canonical pins; the reviewed local variants still require an audited final launcher. |
| 7. Physical boot and graphics | Only after a bootable image and matching EFI are checked, identify the whole ADATA by model, serial and capacity and verify its backup. Qualify visible DisplayPort output first, then Navi 21 acceleration and RenderBox. | [Physical and GPU gates](../../stacks/NAVI21-Z790-HAO-TEST.md) and [Navi 21 inventory](../../stacks/NAVI21.md). No acceleration claim follows from a working kernel or Metal-device initialization alone. |

## Continue dogansan's verified store

His bootstrap run completed. The three collection-bound rows remain absent.
On his Tahoe `25G429` host, run the producer as the regular user:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
python3.14 -I "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/produce_z790_kernel_repairs.py" \
  --attempt repair-1
```

It verifies the exact BootKC, kit and build-record hashes from the reported
bootstrap; derives the four Intel KDK donor binaries from that kit; mounts
the pinned RosettaOS source **read-only**; runs the HAO profile, IntelCommpage,
repair and binding producers; checks the binding against the bootstrap
collection; then registers exactly three local input rows. It accepts no
disk identifier or EFI destination and does not use the ADATA. A stopped run
keeps its `producer.log` and changes no input row until every producer and
the binding self-test pass. The completed bootstrap still cannot be installed.

The chronological reports, hash investigations and superseded attempts are
retained in [the evidence log](firstboot/INPUT-PRODUCTION.md). They explain
why particular local variants were accepted; they are not additional steps
to run after a matching input row is already present.

This entire fresh-machine sequence has **not** yet been independently
replayed from an empty store. Its individual producer outputs and current
22-row inventory are dogansan's reported Tahoe-host results. A different
machine must compare its own hashes and stop on a mismatch; the table is a
route through the current sources, not a claim of a completed Z790 install.
