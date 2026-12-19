# Z790 first-boot EFI and image-only handoff

**December 19 physical update:** Dogansan transferred and verified the
corrected `navi21-2` image. Its first boot reached `WindowServer` but showed a
black DisplayPort screen. Adding only `agdpmod=pikera` to the ADATA EFI made
DisplayPort show the Apple progress bar and brought the framebuffer online;
the bar then remained near its midpoint. See the
[physical boot report](PHYSICAL-BOOT-REPORT.md#navi-21-image-physical-boots-december-19)
and [current build/qualification guide](../BUILD.md). The next comparison is
one boot from the ADATA with Windows/Linux and FAT/exFAT data drives isolated, retaining
the same DisplayPort cable after the [config-only Language Chooser edit](LANGUAGE-CHOOSER-EFI-TRIAL.md). The X299 record points to a possible
Setup Assistant storage wait; the Z790 log starts the exFAT service but does
not identify a blocked mount. No new image build or disk write is needed for
that test. For a future fresh build, the GPU reference
producer now adds `agdpmod=pikera` and the final builder requires it. This
does not change the already built `navi21-2` image or its recorded hashes.

**Historical first-boot handoff; new build paused.** Follow the [single
current build guide](../BUILD.md). The seven-kext EFI fixes CryptexFixup,
but it still contains `-radvesa` and this handoff does not package the Navi
21 userspace driver into the first image. Do not use the historical `final-3`
image as a new physical boot candidate.

Dogansan's later Navi 21 `navi21-2` file image completed its 100 GiB assembly.
Its last EFI check stopped because HAO's generic post removed `-v`. The
[current guide](../BUILD.md#finish-dogansans-existing-navi21-2-image) now
finishes that existing file image without rebuilding it.

The [historical Z790 build record](../BUILD-PATH.md) is retained for audit.
This page inventories the historical first-boot source and its checks. The already written `final-3` image and its six-kext EFI are evidence; the EFI-only CryptexFixup trial cleared its cryptex error, but WindowServer then failed. The seven-kext candidate below still contains `-radvesa` and lacks Navi 21 image integration. A new complete offline image is required before another physical boot.

## Installation status and next owner

Dogansan reports that the final file image and matching EFI passed the local
builder checks, the read-only ADATA preflight passed, and the guarded
whole-disk transfer completed with matching physical readback and 428
byte-identical EFI files. The [sanitized transfer report](physical-transfer-reported-20261218.json)
records the result. The [first physical attempts](PHYSICAL-BOOT-REPORT.md)
reached the Apple logo, then a black screen and reboot. The verbose attempt
showed OS cryptex authentication error 80. The checked
[EFI-only trial](CRYPTEX-EFI-TRIAL.md) cleared that error, and WindowServer
then aborted in CoreDisplay. Unlike the X299 Radeon VII image, this base
image has **no integrated Navi 21 userspace recipe**. Follow the
[single current build guide](../BUILD.md). The offline
overlay is not an installed RX 6800 XT driver.

| Stage | Status | Next action |
| --- | --- | --- |
| Apple inputs, sanitized/private EFI checks, ADATA target | Dogansan reported matching hashes for the 26B131 IPSW, 25G342 installer and KDK; the EFI and source audits passed. The ADATA backup archive has a reported SHA-256. | No repeat inventory or new download requested. Keep the existing Tahoe boot path and ADATA unchanged. |
| HAO input production | Dogansan reports **25 of 25 core rows present**, zero hash mismatches, zero X299-bound repair inputs, and a passing Z790 binding self-test. KDK, `fl` and PatcherSupportPkg also passed staging. | [Reported repair hashes](kernel-repair-report-20261218.json) are checked against his local files by the final builder. |
| Z790 image and final EFI | Dogansan's `final-3` report records a 100 GiB image, final BootKC, binder and generated EFI; the [exact JSON he sent](final-evidence-reported-20261218.json) has SHA-256 `9ff0dbb35f12c6a6e008167a9b1632298e9de3dbf9fbc9b93c82fc96847469ba`. The staged local kit made with 13 X299-substitute rows remains **not installable**. | Rehash the actual image and bound EFI on his Tahoe host before any ADATA write; the JSON alone does not prove a disk or GPU result. |
| Physical test | ADATA transfer, 100 GiB readback, APFS growth and 428-file EFI comparison reported passed. Four attempts reached an Apple logo, then black screen and reboot; a fifth `-v` attempt showed OS cryptex `Authentication error (80)`. The CryptexFixup trial cleared error 80, but WindowServer then aborted in CoreDisplay. | [Follow the single current build guide](../BUILD.md). Keep Tahoe and the old ADATA evidence intact. No GPU cause has been isolated. |
| Navi 21 offline candidate | Dogansan built five signed bundles on his Tahoe host; his manifest matches the independently checked 25G342 unsigned inputs. | [Integrate into a new file image](../BUILD.md#steps-34-integrate-graphics-and-rebuild-the-file-image) before another ADATA write. No Z790 physical graphics result has been reported. |

The target image is **100 GiB**. Any larger free-space figure in a build
launcher refers to temporary space on the Tahoe build host. There is no
request for another installation disk. A compressed-backup integrity test is
relevant immediately before erasing the ADATA, not before building an image.

This is the public source for the **experimental** HAO Golden Gate `26B131`
first-boot path prepared for dogansan's ASUS ROG Maximus Z790 Dark Hero,
i5-14600K and Gigabyte RX 6800 XT (`1002:73bf`, revision `c1`). Dogansan
consented to publication of the sanitized hardware material. Other owners
must check their own ACPI, USB map, PCI paths and firmware settings.

**Historical `final-3` result:** The source patch and HAO plan passed offline. A local
422-file six-kext candidate made from dogansan's full sanitized Tahoe reference passed
OpenCore 1.0.5 `ocvalidate`. That check did not establish that the cryptex kext was present.
**Corrected source check:** A fresh 424-file candidate includes the pinned CryptexFixup 1.0.5 files, has `-crypt_force_avx` and `-v` from its initial build, passes the dedicated EFI gate and OpenCore 1.0.5 `ocvalidate`. The HAO configuration audit has zero untraced
elements after 32 board-specific, explicitly provisional explanations and
exact inventories for all seven kexts. A synthetic identity test
showed that HAO's `board_reference` builder carries four private SMBIOS
fields into its output. Dogansan independently repeated the historical
six-kext offline checks with his private reference; those old hashes are
preserved in the `final-3` evidence, not used as new-build acceptance values.
A separate local
`--stage-kit --link-on-target` experiment completed and its base EFI passed
`ocvalidate`; it used 13 locally overridden X299 input rows and has **not**
been assembled into a Z790 image. Dogansan's separate Tahoe-host run staged
the kit from his verified inputs and, after a bounded cryptex detach retry,
completed the [100 GiB bootstrap image and BootKC](bootstrap-report-20261217.json).
He then produced the [three Z790 kernel repairs](kernel-repair-report-20261218.json)
and reported a passing binding self-test. The bootstrap image itself cannot
boot. His separate [`final-3` report](final-evidence-reported-20261218.json)
records the completed 100 GiB file image, final BootKC and EFI checks.
Dogansan then reported a complete [physical ADATA transfer](physical-transfer-reported-20261218.json)
with full readback and matching installed EFI. The first four physical
attempts [failed after the Apple logo](PHYSICAL-BOOT-REPORT.md). **No VM
Finder, successful physical boot, RX 6800 XT display output or acceleration
is verified.**

The historical seven-kext EFI candidate retained `-radvesa` as a
software-framebuffer baseline and included the cryptex fix at creation.
Dogansan already applied the [EFI-only correction](CRYPTEX-EFI-TRIAL.md) to
the ADATA. The [current build](../BUILD.md) requires Navi 21 in a new image
and removes `-radvesa` before its next physical boot.

## Published files

| File | Purpose |
| --- | --- |
| [`manifest.json`](manifest.json) | SHA-256 lock for every file in this public first-boot handoff; `tools/verify_repo.py` checks it. |
| [`final-evidence-reported-20261218.json`](final-evidence-reported-20261218.json) | Exact file-image report received from dogansan for the completed `final-3` run. It records local hashes; it is not a physical boot report. |
| [`physical-transfer-reported-20261218.json`](physical-transfer-reported-20261218.json) | Sanitized report of the completed ADATA transfer, full readback, APFS growth and exact installed EFI comparison. The subsequent physical boot result is recorded separately. |
| [`inspect_adata_write.py`](inspect_adata_write.py) | Read-only check of the actual final image, companion BootKC and EFI files, backup and current ADATA target identity before preparing a whole-disk transfer. |
| [`write_adata.py`](write_adata.py) | Historical `final-3` writer, now disabled before any write. Its old image lacks the integrated Navi 21 stack. The new offline image requires a separately checked writer bound to its exact hashes. |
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
| [`make_gg_candidate.py`](make_gg_candidate.py) | Derive the seven-kext Golden Gate first-boot reference from a **local sanitized full Tahoe EFI** made by the [existing Z790 guide](../STEP-BY-STEP.md). Remove inherited BE200 spoof, old GPU injection, Tahoe kernel patches and stale NVRAM overrides. |
| [`firstboot-config.plist`](firstboot-config.plist) | **Canonical corrected** sanitized config with CryptexFixup after Lilu, `-crypt_force_avx`, `-v` and `prev-lang:kbd` in NVRAM/Delete; SHA-256 `46a2789bdd56a1ad8a8152e21a9afbdf8cdab83f35de2a73b20f0256aa51cf11`. Dummy identifiers; no binaries. |
| [`firstboot-config-final3-historical.plist`](firstboot-config-final3-historical.plist) | Historical six-kext `final-3` input, SHA-256 `0643beed4705fbf7d262ba36d215eabc44668ff88503c086e334e5502c60e669`. Do not use for a new build. |
| [`prepare_cryptex_efi.py`](prepare_cryptex_efi.py) and [`CRYPTEX-EFI-TRIAL.md`](CRYPTEX-EFI-TRIAL.md) | Reproducible, EFI-only test against dogansan's actual final-3 config. The script stages a private config and the two hash-checked CryptexFixup 1.0.5 files from HAO's pinned OCLP source without modifying a disk. The guide covers the guarded two-file ADATA EFI change and one boot attempt. |
| [`personalize_z790_efi.py`](personalize_z790_efi.py) | Locally copy only `SystemSerialNumber`, `MLB`, `SystemUUID` and `ROM` from the owner's working private EFI into a new private candidate. It refuses to overwrite an existing output. Never publish that output. |
| [`write_z790_audit.py`](write_z790_audit.py) and [`z790-target-audit.json`](z790-target-audit.json) | Generate and show the 33 provisional Z790 reasons, including the Language Chooser NVRAM deletion, and file hashes for all seven first-boot kexts. The checked JSON has SHA-256 `a1ef1eb75262dad5be77e67ba1b357a6fabe89fc30f664877b392ff62bcd16df`. |
| [`check_z790_input_rows.py`](check_z790_input_rows.py) | Read-only presence inventory of core HAO input rows; `--hash` also rechecks existing rows and may read many gigabytes. It flags local X299-named repair inputs and directory-symlink roots that HAO cannot stage. |
| [`activate_fl_variant.py`](activate_fl_variant.py) | Guarded local registration of the Tahoe-host `fl` binary whose SHA-256 independently matches the retained X299 build. The canonical HAO release pin remains recorded; no image, EFI or disk is touched. |
| [`normalize_stage_row_paths.py`](normalize_stage_row_paths.py) | Check all bootstrap input roots and, with `--apply`, point local HAO folder rows at their existing real directories. HAO's `cp -Rpc` preserves a root symlink and refuses the staged copy; this fixes that path issue for every affected row without moving artifacts or changing hashes. |
| [`hao-cryptex-detach-retry.patch`](hao-cryptex-detach-retry.patch) | Incremental source delta for an already patched HAO checkout: retries only transient `hdiutil detach` busy status 16, up to seven times with three-second pauses. The complete Z790 source patch includes the same change for fresh checkouts. Persistent errors still stop the build; no force detach is used. |
| [`bootstrap-report-20261217.json`](bootstrap-report-20261217.json) | Sanitized report of dogansan's completed 100 GiB bootstrap, including the BootKC, kit and build-record hashes. The next producer rechecks the actual files on his Tahoe host. |
| [`produce_z790_kernel_repairs.py`](produce_z790_kernel_repairs.py) | Guarded one-command producer for the three missing collection-bound input rows. It uses the measured Z790 BootKC and the staged 25G342 KDK, performs a binding self-test, and only then updates those three local HAO row files. It does not write an image, boot EFI or physical disk. |
| [`kernel-repair-report-20261218.json`](kernel-repair-report-20261218.json) | Dogansan's reported hashes for the three Z790 repair rows and their bootstrap binding self-test. The staged-kit check rehashes the corresponding local outputs before final assembly. |
| [`canonical-input-hashes.json`](canonical-input-hashes.json) | The 25 core row pins from the public HAO `b3367205` source after applying the published Z790 patch; one tracked source file uses HAO's `-` pin. |
| [`check_z790_kit.py`](check_z790_kit.py) | Read-only check of the staged kit, its `golden-run` build record, the HAO source checkout, and all 25 input hashes, including dogansan's three measured repair variants. The final BootKC binding is checked after image assembly. |
| [`build_z790_bootstrap.py`](build_z790_bootstrap.py) | Guarded, nonbootable 100 GiB file-image producer on the tester's Tahoe host. It checks all 22 present core input hashes, HAO's KDK/`fl`/PatcherSupportPkg support rows, root directory path types, the exact published cryptex source delta and the private Z790 reference before creating a folder. `--attempt` safely preserves earlier stopped runs. It has no physical-disk target. |
| [`build_z790_final.py`](build_z790_final.py) | Current guarded, **file-backed** final builder. It stages the 13-patch first-boot kit, leaves optional caches out, assembles the image and checks the image-generated EFI, final BootKC binding and OpenCore configuration. It has no physical-disk argument. |
| [`produce_navi21_extensions.py`](produce_navi21_extensions.py) | Checks dogansan's published five-bundle manifest and packages its exact signed files into a new locked 25G342 extensions role. If an earlier run preserved the role before registering its lock row, it audits every entry and resumes registration without replacing the artifact. Selects that role only in the Z790 final image recipe; does not change an installed system or disk. |
| [`prepare_navi21_reference.py`](prepare_navi21_reference.py) | Makes a private GPU-boot EFI copy from the locked historical six-kext reference and the pinned CryptexFixup trial files, or from an already corrected seven-kext reference. It checks CryptexFixup and OpenCore, adds `-v` and `-crypt_force_avx` where needed, removes `-radvesa`, and records the former row for recovery. No installed EFI changes. |
| [`finalize_navi21_efi.py`](finalize_navi21_efi.py) | Finalizes the already assembled Z790 file image after HAO's generic post removes `-v`: checks both EFI copies, restores diagnostic `-v` in only their configs, updates the exported manifest and verifies the bound image. The named build folder may sit on any separately mounted APFS build volume; no physical disk is a target. |
| [`final-evidence-reported-navi21-20261218.json`](final-evidence-reported-navi21-20261218.json) | Dogansan's reported final `navi21-2` file-image and EFI hashes after successful finalization; physical boot remains untested. |
| [`navi21-image-audit-reported-20261218.json`](navi21-image-audit-reported-20261218.json) | Dogansan's read-only audit of all five installed Navi 21 bundle trees, ten signed executables and the pinned GPU compiler in the `navi21-2` file image. Physical GPU operation remains untested. |
| [`inspect_navi21_adata.py`](inspect_navi21_adata.py) | Read-only preflight for that exact image and audit, the known ADATA backup, target serial fingerprint, current two-partition layout and source-disk separation. |
| [`write_navi21_adata.py`](write_navi21_adata.py) | Rechecks the same pins, then erases only the identified dedicated ADATA SU630, writes and reads back the image, relocates GPT, expands APFS and verifies the installed EFI. It is specific to dogansan's reported files and hardware. |
| [`inspect_navi21_image.py`](inspect_navi21_image.py) | Attaches the newly built 100 GiB image read-only, compares the five installed Navi 21 bundle trees with the staged signed role and checks the compiler file before detaching. A passing result is required before preparing any new physical write. |
| [`sync_z790_target_data.py`](sync_z790_target_data.py) | Updates an already patched HAO checkout with the published Z790 OpenCore reasons and kext inventories before staging a new final kit. The canonical source patch now carries the same data. |
| [`build_z790_image_only.sh`](build_z790_image_only.sh) | Older low-level file-image launcher for an already staged kit; the ordered path uses `build_z790_final.py`. |
| [`verify_exact_efi.py`](verify_exact_efi.py) | After a final image build and target EFI copy, compare the built and installed EFI trees byte for byte, excluding only Finder/FAT32 metadata. A differing or extra substantive file fails. |

No Apple binaries, third-party kexts, private identifiers or complete boot
EFI are shipped here. The complete EFI must be generated locally from the
owner's inputs and then modified by HAO's **image-specific** post step.

**Storage sizes:** The Z790 recipe declares a **100 GiB target image file**;
dogansan's dedicated **240.1 GB ADATA SU630** is large enough for that image.
The guarded final builder requires 240 GiB free on the separate APFS
*build volume* before staging and 150 GiB after staging, for temporary image
assembly and margin. That is not an ADATA capacity requirement or a measured
Z790 peak. Dogansan's dedicated `/Volumes/HAOIMG` has 402 GiB free by his
latest report. No second installation disk is required.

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

curl -fL --output "$Z790_WORK/CryptexFixup-1.0.5-RELEASE.zip" \
  https://github.com/acidanthera/CryptexFixup/releases/download/1.0.5/CryptexFixup-1.0.5-RELEASE.zip
shasum -a 256 "$Z790_WORK/CryptexFixup-1.0.5-RELEASE.zip"
python3 "$Z790_GRAPHICS/make_gg_candidate.py" \
  --source-efi "$Z790_WORK/hardware-reference/EFI" \
  --cryptexfixup-zip "$Z790_WORK/CryptexFixup-1.0.5-RELEASE.zip" \
  --output "$Z790_WORK/gg-firstboot-sanitized"
python3 "$Z790_GRAPHICS/check_cryptex_efi.py" \
  "$Z790_WORK/gg-firstboot-sanitized"
shasum -a 256 "$Z790_WORK/gg-firstboot-sanitized/EFI/OC/config.plist"
"$Z790_WORK/ocvalidate" \
  "$Z790_WORK/gg-firstboot-sanitized/EFI/OC/config.plist"
```

The release archive must hash to `25041d94a0fe9a0261caf0ba89b36dfcb21682bf3c697a34bcaddc839576ab30`. The builder verifies the archive and both kext files before creating any candidate. For dogansan's inspected reference, the config SHA should equal `5561f53ec2d108a042191a145b3565eaf9762c1222cc5a346511f6f1fb8dfba4`. Different hardware inputs require review, not a forced hash match.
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
python3 "$Z790_GRAPHICS/check_cryptex_efi.py" \
  "$Z790_WORK/gg-firstboot-private"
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

The current [final image builder](build_z790_final.py) checks dogansan's
source-built Z790 variants, including the three measured repair rows, against
their public hashes. It stages the kit, invokes the strict
[`check_z790_kit.py`](check_z790_kit.py) gate, assembles a file image and
checks the generated EFI against the **final** BootKC and binder record.
The local kit made with X299 substitute rows fails this gate and remains
unusable. Dogansan reports a completed ADATA SU630 backup, all 25 core rows
present and a passing bootstrap binding self-test. A passing input gate alone
does not prove a physical boot or RX 6800 XT acceleration.

The private identifiers are preserved from the locked reference, but HAO
replaces OpenCore core files and adds image-specific repairs. The final boot
EFI is therefore the build output, not the earlier first-boot reference.
After copying that EFI to a dedicated target's ESP, run
`verify_exact_efi.py --expected /path/to/built/EFI --actual
/path/to/mounted/EFI` and require `EFI MATCH`.

There is **no** whole-disk write in this source handoff. Dogansan plans to
dedicate the entire 240.1 GB ADATA SU630 after his backup. Any later
write must target the verified **entire** dedicated ADATA drive by its freshly
read model, serial and capacity; `diskN` alone is not a stable identity.
The USB flash drive is excluded for the first physical test.
