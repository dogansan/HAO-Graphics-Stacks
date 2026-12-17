# Z790 first-boot EFI and image-only handoff

The [current Z790 build path](../BUILD-PATH.md) is the ordered entry point.
This page inventories the first-boot source and its checks.

## Installation status and next owner

**Do not erase the ADATA yet.** The Z790 source plan and first-boot EFI pass
offline checks, but there is no built, verified Z790 Golden Gate image or
matching final EFI. The next blocker is **our build procedure**, not a new
hardware report from dogansan.

| Stage | Status | Next action |
| --- | --- | --- |
| Apple inputs, sanitized/private EFI checks, ADATA target | Dogansan reported matching hashes for the 26B131 IPSW, 25G342 installer and KDK; the EFI and source audits passed. The ADATA backup archive has a reported SHA-256. | No repeat inventory or new download requested. Keep the existing Tahoe boot path and ADATA unchanged. |
| HAO input production | Dogansan's 25-core-row inventory reported **3 missing, 0 hash mismatches, 0 X299-bound repair inputs**. KDK, `fl` and PatcherSupportPkg then passed staging. The next stop was a `codeid_carrier` root directory symlink that HAO copied as a link; other folder rows may have the same path type. | [Check and resolve every affected folder-row path](INPUT-PRODUCTION.md#ninth-run-build-and-record-the-nonbootable-z790-bootkc), then run a fresh file-only bootstrap and report its measured BootKC. |
| Z790 image and final EFI | No Z790-specific BootKC, repair binding, complete bootable image or final EFI has been verified. The staged kit made with 13 X299-substitute rows is **not installable**. | After the bootstrap collection is measured, derive and bind its repairs, then build and check the final image and EFI. |
| Physical test | Not started. | Only after the image and EFI checks pass, verify the backup and freshly identify the whole 240.1 GB ADATA SU630. The first boot uses `-radvesa`. Navi 21 acceleration and a visible VM Finder session are not prerequisites for this first hardware test. |

The target image is **100 GiB**. Any larger free-space figure in a build
launcher refers to temporary space on the Tahoe build host. There is no
request for another installation disk. A compressed-backup integrity test is
relevant immediately before erasing the ADATA, not before building an image.

This is the public source for the **experimental** HAO Golden Gate `26B131`
first-boot path prepared for dogansan's ASUS ROG Maximus Z790 Dark Hero,
i5-14600K and Gigabyte RX 6800 XT (`1002:73bf`, revision `c1`). Dogansan
consented to publication of the sanitized hardware material. Other owners
must check their own ACPI, USB map, PCI paths and firmware settings.

**Current result:** The source patch and HAO plan pass offline. A local
422-file candidate made from dogansan's full sanitized Tahoe reference passes
OpenCore 1.0.5 `ocvalidate`. The HAO configuration audit has zero untraced
elements after 32 board-specific, explicitly provisional explanations and
exact inventories for the six retained kexts. A synthetic identity test
showed that HAO's `board_reference` builder carries four private SMBIOS
fields into its output. Dogansan independently repeated the offline checks
with his private reference: the sanitized first-boot config hash and Z790
audit hash matched the values below, and `ocvalidate` passed. A separate local
`--stage-kit --link-on-target` experiment completed and its base EFI passed
`ocvalidate`; it used 13 locally overridden X299 input rows and has **not**
been assembled into a Z790 image. Dogansan's separate Tahoe-host run staged
the kit from his verified inputs and, after a bounded cryptex detach retry,
completed the [100 GiB bootstrap image and BootKC](bootstrap-report-20261217.json).
The BootKC is the input for the three Z790 repair producers; the bootstrap
image itself cannot boot. **No complete Z790 Golden Gate image, VM Finder,
physical boot, RX 6800 XT display output or acceleration is verified.**

The first boot uses `-radvesa` for a software framebuffer. The separate
[Navi 21 overlay](../../../stacks/NAVI21.md) is a later graphics test, not a
prerequisite for preparing this base image.

## Published files

| File | Purpose |
| --- | --- |
| [`manifest.json`](manifest.json) | SHA-256 lock for every file in this public first-boot handoff; `tools/verify_repo.py` checks it. |
| [`INPUT-PRODUCTION.md`](INPUT-PRODUCTION.md) | Dependency-ordered source and input checklist. It records each producer result, the three BootKC-dependent rows, the now-resolved hash mismatches and the installation stop point. |
| [`start_input_production.sh`](start_input_production.sh) | First executable Tahoe-host producer: verifies the pinned 26B131 IPSW, obtains HAO's SHA-256-pinned `ipsw` 3.1.737 without changing the host's version, and creates only Golden Gate userspace input files on an APFS scratch volume. It has no physical-disk target. |
| [`register_userspace_and_kernel.py`](register_userspace_and_kernel.py) | Second Tahoe-host run: verifies and registers the userspace payload, packages the 26B131 Intel kernel from its read-only System image, and registers the kernel row. It does not write an image or physical disk. |
| [`produce_tahoe_donors.py`](produce_tahoe_donors.py) | Third Tahoe-host run: verifies the pinned 25G342 installer/KDK and produces eight Tahoe core rows plus the OS cache from HAO source, checking each result before registration. It has no image or physical-disk target. |
| [`collect_tahoe_boot_diagnostics.py`](collect_tahoe_boot_diagnostics.py) | Packages only four small text records needed to compare the boot-donor hash mismatch; it excludes EFI, KDK and Apple binaries. |
| [`produce_hao_helpers.py`](produce_hao_helpers.py) | Independent Tahoe-host build and hash check for four HAO helper dylibs while the boot-role variant is reviewed; no image or disk target. |
| [`verified-local-variants.json`](verified-local-variants.json) and [`activate_verified_variants.py`](activate_verified_variants.py) | Exact five-row variant record and guarded source/store activation. The four helper hashes match independently retained X299 source builds; the boot role has matching payload bytes but different extracted-file modes. The older HAO hashes remain documented. |
| [`produce_builder_support.py`](produce_builder_support.py) | Batches pinned OpenCore and Python archive acquisition, 13 verified wheels, HAO's Python site producer and OCLP source rebuild. Five core support rows are registered only when their original HAO hashes match. |
| [`produce_runtime_support.py`](produce_runtime_support.py) | Builds the pinned code identity carrier. Given an exact HAO-pinned runtime archive as an optional input, it completes and verifies the runtime from the registered 26B131 images. It does not target an image, EFI or disk. |
| [`assets/hao-runtime-26B131-5a7d3fc49758-public.tar.gz`](assets/hao-runtime-26B131-5a7d3fc49758-public.tar.gz), [`assets/HAO-RUNTIME-LICENSE.txt`](assets/HAO-RUNTIME-LICENSE.txt), [`runtime-support-variant.json`](runtime-support-variant.json) and [`activate_x299_runtime_variant.py`](activate_x299_runtime_variant.py) | Public, source-identified initial X299 Runtime variant and guarded Z790 reproduction. The archive has no completed Apple stubs or modified dyld. Its source, missing optional components and differences from HAO's unavailable release asset are recorded. The CodeID input is built from source on the Tahoe host. |
| [`runtime-row-lines.txt`](runtime-row-lines.txt) and [`reconcile_runtime_and_native.py`](reconcile_runtime_and_native.py) | Exact X299 Runtime row hash inputs (paths, modes and SHA-256 values, without Apple bytes) and guarded metadata repair. The Runtime row passed on dogansan's host; the script now checks Finder files at every depth in the native donor. It refuses to alter file content, image, EFI or disk. |
| [`make_gg_candidate.py`](make_gg_candidate.py) | Derive the six-kext Golden Gate first-boot reference from a **local sanitized full Tahoe EFI** made by the [existing Z790 guide](../STEP-BY-STEP.md). Remove inherited BE200 spoof, old GPU injection, Tahoe kernel patches and stale NVRAM overrides. |
| [`firstboot-config.plist`](firstboot-config.plist) | Expected sanitized config from the inspected handoff; SHA-256 `0643beed4705fbf7d262ba36d215eabc44668ff88503c086e334e5502c60e669`. It has dummy identifiers and no runnable EFI binaries. |
| [`personalize_z790_efi.py`](personalize_z790_efi.py) | Locally copy only `SystemSerialNumber`, `MLB`, `SystemUUID` and `ROM` from the owner's working private EFI into a new private candidate. It refuses to overwrite an existing output. Never publish that output. |
| [`write_z790_audit.py`](write_z790_audit.py) and [`z790-target-audit.json`](z790-target-audit.json) | Generate and show the 32 provisional Z790 reasons and file hashes for the six retained kexts. The checked JSON has SHA-256 `eb97f2f883be3b11237df2c0027a200d5e04f5af41aa790075dc9d2a7c686ca4`. |
| [`check_z790_input_rows.py`](check_z790_input_rows.py) | Read-only presence inventory of core HAO input rows; `--hash` also rechecks existing rows and may read many gigabytes. It flags local X299-named repair inputs and directory-symlink roots that HAO cannot stage. |
| [`activate_fl_variant.py`](activate_fl_variant.py) | Guarded local registration of the Tahoe-host `fl` binary whose SHA-256 independently matches the retained X299 build. The canonical HAO release pin remains recorded; no image, EFI or disk is touched. |
| [`normalize_stage_row_paths.py`](normalize_stage_row_paths.py) | Check all bootstrap input roots and, with `--apply`, point local HAO folder rows at their existing real directories. HAO's `cp -Rpc` preserves a root symlink and refuses the staged copy; this fixes that path issue for every affected row without moving artifacts or changing hashes. |
| [`hao-cryptex-detach-retry.patch`](hao-cryptex-detach-retry.patch) | Incremental source delta for an already patched HAO checkout: retries only transient `hdiutil detach` busy status 16, up to seven times with three-second pauses. The complete Z790 source patch includes the same change for fresh checkouts. Persistent errors still stop the build; no force detach is used. |
| [`bootstrap-report-20261217.json`](bootstrap-report-20261217.json) | Sanitized report of dogansan's completed 100 GiB bootstrap, including the BootKC, kit and build-record hashes. The next producer rechecks the actual files on his Tahoe host. |
| [`produce_z790_kernel_repairs.py`](produce_z790_kernel_repairs.py) | Guarded one-command producer for the three missing collection-bound input rows. It uses the measured Z790 BootKC and the staged 25G342 KDK, performs a binding self-test, and only then updates those three local HAO row files. It does not write an image, boot EFI or physical disk. |
| [`canonical-input-hashes.json`](canonical-input-hashes.json) | The 25 core row pins from the public HAO `b3367205` source after applying the published Z790 patch; one tracked source file uses HAO's `-` pin. |
| [`check_z790_kit.py`](check_z790_kit.py) | Read-only check of the staged kit, its `golden-run` build record, the HAO source checkout, and the 25 input hashes. It accepts only the documented canonical or exact reviewed variant hashes and still cannot certify the final BootKC or a physical boot. |
| [`build_z790_bootstrap.py`](build_z790_bootstrap.py) | Guarded, nonbootable 100 GiB file-image producer on the tester's Tahoe host. It checks all 22 present core input hashes, HAO's KDK/`fl`/PatcherSupportPkg support rows, root directory path types, the exact published cryptex source delta and the private Z790 reference before creating a folder. `--attempt` safely preserves earlier stopped runs. It has no physical-disk target. |
| [`build_z790_image_only.sh`](build_z790_image_only.sh) | Guarded, later **file-backed** build launcher. It requires the kit, build record and HAO checkout; it accepts no physical disk identifier and passes no `--disk` flag. Do not run until every input and final BootKC repair path is checked. |
| [`verify_exact_efi.py`](verify_exact_efi.py) | After a final image build and target EFI copy, compare the built and installed EFI trees byte for byte, excluding only Finder/FAT32 metadata. A differing or extra substantive file fails. |

No Apple binaries, third-party kexts, private identifiers or complete boot
EFI are shipped here. The complete EFI must be generated locally from the
owner's inputs and then modified by HAO's **image-specific** post step.

**Storage sizes:** The Z790 recipe declares a **100 GiB target image file**;
dogansan's dedicated **240.1 GB ADATA SU630** is large enough for that image.
The current experimental image-only launcher separately checks for 220 GiB
free in the selected *Tahoe build folder*, to allow temporary assembly files
and a margin. That is a conservative launcher guard, not an ADATA capacity
requirement or a measured Z790 peak. Choose and measure the build location
before using this launcher; the 16 TB backup drive may be a candidate if its
filesystem, free space and backup separation are suitable. No second 220 GiB
installation disk is required.

## Reproduce the offline first-boot check

Complete [Steps 1–4 of the Z790 guide](../STEP-BY-STEP.md) first. Those steps
produce `hardware-reference/EFI` from a working Tahoe EFI, pinned OpenCore
1.0.5 and the exact `25G342` `apfs_aligned.efi`. Use a clean HAO checkout at
`b3367205d7244fb4289a186cb487fea3f3a40235` with
[`hao-source-26b131.patch`](../hao-source-26b131.patch) applied. The paths
below assume the guide's `$HOME/z790-hao-work` layout:

```sh
Z790_WORK="$HOME/z790-hao-work"
Z790_GRAPHICS="$Z790_WORK/HAO-Graphics-Stacks/ports/z790-navi21/firstboot"
Z790_HAO="$Z790_WORK/hao-patcher"

python3 "$Z790_GRAPHICS/make_gg_candidate.py" \
  --source-efi "$Z790_WORK/hardware-reference/EFI" \
  --output "$Z790_WORK/gg-firstboot-sanitized"
shasum -a 256 "$Z790_WORK/gg-firstboot-sanitized/EFI/OC/config.plist"
"$Z790_WORK/ocvalidate" \
  "$Z790_WORK/gg-firstboot-sanitized/EFI/OC/config.plist"
```

For dogansan's inspected reference, the config SHA should equal the value
above. Different hardware inputs require review, not a forced hash match.
The helper rejects non-placeholder identities in its source.

The owner's real identifiers are inserted **only on that owner's Mac**. Use
the private EFI already booting Tahoe as the identity source; never send it
or the output to us:

```sh
umask 077
python3 "$Z790_GRAPHICS/personalize_z790_efi.py" \
  --sanitized "$Z790_WORK/gg-firstboot-sanitized" \
  --private-efi /path/to/your/working/private/EFI \
  --output "$Z790_WORK/gg-firstboot-private"
"$Z790_WORK/ocvalidate" \
  "$Z790_WORK/gg-firstboot-private/EFI/OC/config.plist"
```

Use **that private reference**, not the published dummy config or an older
Tahoe EFI, as HAO's locked `z790_navi21_reference_efi` input. In the patched
HAO checkout:

```sh
cd "$Z790_HAO"
printf '%s\n' "- $Z790_WORK/gg-firstboot-private" \
  > pipeline/inputs/25G342/z790_navi21_reference_efi
python3 pipeline/lock.py seal pipeline/inputs/25G342 z790_navi21_reference_efi

python3 "$Z790_GRAPHICS/write_z790_audit.py" \
  --hao "$PWD" \
  --efi "$Z790_WORK/gg-firstboot-sanitized/EFI/OC" \
  --audit-output "$Z790_WORK/z790-target-audit.json"
python3 patches/hao-opencore/src/config_reasons.py check \
  "$Z790_WORK/gg-firstboot-private/EFI/OC/config.plist" \
  --kexts "$Z790_WORK/gg-firstboot-private/EFI/OC/Kexts" \
  --target-data "$Z790_WORK/z790-target-audit.json"
python3 -I pipeline/patches.py check
python3 -I pipeline/patches.py plan pipeline/profiles/z790_navi21.json \
  pipeline/targets/z790_navi21.json 26B131/25G342 --skip-optional caches
python3 "$Z790_GRAPHICS/check_z790_input_rows.py" --hao "$PWD"
```

The reason and kext-provenance check passed locally for the synthetic private
candidate. A different actual EFI must pass on its own machine. Share only
the **sanitized** candidate manifest and the command results; the private
EFI, its manifest and SMBIOS values stay local.

## Gate before building an image

The [input-production checklist](INPUT-PRODUCTION.md) names all 25 core rows,
the five remaining outputs still to register or build, including three repair rows
that require a measured BootKC. It is the current stop point for the physical
installation.

The three pinned Apple downloads are necessary but do **not** fill HAO's
derived input rows. The five Tahoe donor trees, Golden Gate kernel and
userspace, Intel Runtime, helper shims and kernel repair/IntelCommpage inputs
must be produced and checksum-locked. See the [HAO input producers](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/docs/inputs.md)
and the [measured Intel X299 repair chain](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/KERNEL-REPAIRS-26B131.md)
for source and provenance. The X299 repair artifact recorded in our local
assembly experiment names an X299 BootKC. Its suitability for a Z790 final
BootKC is **unproven**; it must not be copied as an assumed Z790 result.

The earlier X299 reference-tree inventory showed 1,635 extension paths absent
from its filtered Tahoe donor role. Comparing against the **full** 25G342 KDK
accounts for them: 1,634 paths match byte for byte; one SystemKC-only Radeon
executable has an unexplained 14-byte difference. The [X299 reconstruction
source](https://github.com/kgp-macPro/HAO-X299/blob/main/sources/rebuild-x299-reference-root.py)
and [evidence](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/KERNEL-REPAIRS-26B131.md#exact-reproducibility-boundary)
record this precisely. This attribution does not turn the X299 repair output
into a Z790 repair input.

The upstream HAO and hao-assets repositories currently have no release
carrying the pinned 26B131 inputs; [HAO issue 103](https://github.com/lythka/hao/issues/103)
also records the unavailable assets. This blocks the **canonical release
asset path**. It did not prevent our X299 build: we produced local donor,
helper, runtime and kernel-repair variants from pinned source and Apple
inputs, recorded their actual hashes, and verified the resulting image.
Those X299 variants cannot be relabeled as Z790 inputs.

The source patch now includes `dev-z790-bootstrap.json` and
`dev-z790-bootstrap.txt`. Their plan links a **nonbootable Z790 BootKC without
the three kernel-repair rows**. Once produced from dogansan's own Tahoe
reference and HAO inputs, that collection is the input to HAO's
`commpage-kext`, `build-repairs` and `repair-binding profile` producers.
The final image then binds the resulting repairs to its own BootKC. This is
the local source-build route used on X299; it has not yet been executed or
qualified on Z790.

Our 25G342 Tahoe Recovery VM probe reached `launchd` and `loginwindow` but
the virtual screen remained black, including during a 900-second run. No
Finder or Golden Gate image was observed. This virtual-display limitation
cannot qualify a real RX 6800 XT. A full, recoverable image build and a
physical DisplayPort/EDID test are separate gates.

The separate local kit-staging experiment used the 26B131 / 25G342
recipe, selected `z790_navi21`, stopped at `status: kit staged`, and recorded
`kit.json` SHA-256 `f84a2a35a13127d31c7413496c56df1d1fabd96c488f06ef5e9e2b8249e633a7`.
Its generated base EFI passed OpenCore 1.0.5 `ocvalidate`. This checks the
staging path, not whether its inputs match the published HAO pins or whether
the borrowed repair seeds bind to the final Z790 BootKC. The local checkout
overrode **13** input hashes relative to the public source: Tahoe KC builder;
native, extension, boot and Recovery donors; display, CoreWiFi, code identity,
WindowServer and CoreSpotlight helpers; HAO runtime; and the kernel repair EFI
and binding. This kit is **not** a distributable or installable Z790 build.
It did not write an image or disk.

The current image launcher is the **strict canonical-pin route**. Its
read-only gate compares all 25 core input pins, hashes the 24 content-pinned
rows, and ties the kit to its build record and HAO checkout:

```sh
python3 "$Z790_GRAPHICS/check_z790_kit.py" \
  "$Z790_WORK/z790-kit-work/share" \
  "$Z790_WORK/z790-kit-record" \
  "$Z790_HAO"
```

The local X299-substituted kit fails this gate. For the source-built Z790
variant route, record every actual input hash and producer as in the
[X299 build record](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md),
then qualify a Z790 bootstrap collection and repairs before using a variant
image launcher. A passing input gate still leaves the final BootKC and
image-specific EFI for verification after the build.

Dogansan reports that his ADATA SU630 backup is complete and verified by a
SHA-256 of the compressed image. On his separate Tahoe host, 22 core inputs
now match their HAO hash checks. First produce a nonbootable bootstrap image
and its BootKC, then derive this
board's repairs and stage **his own** complete kit. Our local X299 artifacts
are not a substitute. The final file-backed image build must bind repairs
to its **own** BootKC and produce the matching HAO-generated EFI. The strict
`build_z790_image_only.sh` currently accepts only canonical pins; a Z790
variant requires its own audited launcher before use. The private identifiers
are preserved from the locked reference, but HAO replaces OpenCore core files
and adds image-specific repairs, so the final boot EFI is the build output,
not the earlier first-boot reference. Once that EFI is copied to a dedicated
target's ESP, run `verify_exact_efi.py --expected /path/to/built/EFI --actual
/path/to/mounted/EFI` and require `EFI MATCH`.

There is **no** whole-disk write in this source handoff. Dogansan plans to
dedicate the entire 240.1 GB ADATA SU630 after his backup. Any later
write must target the verified **entire** dedicated ADATA drive by its freshly
read model, serial and capacity; `diskN` alone is not a stable identity.
The USB flash drive is excluded for the first physical test.
