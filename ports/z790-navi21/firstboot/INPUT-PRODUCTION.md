# Z790 26B131 input production and installation gate

This is the chronological producer record, **not an active run order**. The
[single current build guide](../BUILD.md) and
[physical boot report](PHYSICAL-BOOT-REPORT.md) give the current status.
Statements below about what was still missing describe the point in time
of each attempt.

This is the source-build checklist for dogansan's **first, software-framebuffer
boot** on the ASUS Z790 Dark Hero. It is not a Navi 21 acceleration stack.
The three complete Apple archives have been reported with matching SHA-256
values. The private first-boot EFI and OpenCore configuration checks passed.
Dogansan's latest reported inventory is **0 missing, 0 mismatches, 0
X299-bound repair inputs**. CodeID, the complete Runtime row, Tahoe donors
and three Z790 kernel-repair rows all pass HAO's exact hash checks. The
repair binding self-test passed against the measured bootstrap BootKC. The
earlier partial and missing-row results below are retained as a chronological
record. No final image or physical boot is verified yet.

**Fifth and sixth producer results reported by dogansan, 17 December:** He
pulled Graphics commit `f2db177`, activated all five verified local variants,
and ran `produce_builder_support.py` on Tahoe 25G429 using HAOBUILD as APFS
scratch. The four helper variants and the boot-donor variant registered with
their previously documented exact hashes. OpenCore 1.0.5, both pinned Python
archives, all 13 pinned wheels, the assembled Python site
(`caf664fc41345fe3a1a711d01da97bc312a982a1890a313b614692c1059ef81f`)
and OCLP source
(`ff509df01f179a2d4281372115d6e637a11fa76e2fb7cdb1c643b30f9fc91e08`)
also registered. His immediately following `--hash` inventory reported
**5 missing, 0 mismatch, 0 X299-bound repair inputs**. These are his terminal
results; this machine has not inspected his private store. The ADATA was not
used.

**Fourth producer result reported by dogansan, 17 December:** All four helper
dylibs compiled, but the canonical HAO input pins rejected them. Their file
hashes are `13894225...` (display), `9ba1cc66...` (CoreWiFi),
`4484485e...` (WindowServer filter), and `d95d380d...` (CoreSpotlight).
Each hash exactly matches an independently retained X299 build from the same
HAO source; these are reproducible source-built variants, not canonical HAO
release assets. No helper was linked, so the inventory correctly remained
**15 missing, 0 mismatch, 0 X299-bound**. The fifth reviewed variant is his
already-produced boot-donor role (`cc52dedc...`): its 134 payload paths and
file hashes match the local X299 role, with the recorded extracted file modes
different. The complete exact hashes and source relationship are in
[`verified-local-variants.json`](verified-local-variants.json).

**First producer result reported by dogansan:** On 16 December, the revised
`start_input_production.sh` completed on Tahoe 25G429 with
`Z790_SCRATCH=/Volumes/HAOBUILD`. It fetched and verified pinned blacktop
`ipsw` 3.1.737, rechecked the complete 26B131 IPSW and reported all four
userspace images ready: `141-12228-174.dmg.aea` (filesystem),
`141-12293-176.dmg.aea` (SystemOS), `141-12233-179.dmg` (AppOS) and
`141-12278-177.dmg` (RosettaOS). This is the tester's terminal report; the
payload was subsequently independently row-hashed and registered, as recorded
below. No ADATA write occurred.

**Second producer result reported by dogansan:** On 17 December, the second
run verified and registered `golden_gate_userspace` at
`060bd378064461f4778fb3c312dffc7f181a1a0d3f534bdf76fefb4ba7798038`
and `darwin27_kernel` at
`3c9317518535791503970fbec322b9bba70e91f3a233536205ccd77b047ffc83`.
The immediately following full input inventory reported **22 missing, zero
mismatches, zero X299-bound repair inputs**. These are his terminal results;
the private host store has not been independently inspected from this machine.

**Third producer result reported by dogansan:** The 25G342 installer and KDK
matched their full SHA-256 pins; `donor-inputs` reported 62 found, zero required
or optional missing, and eight target-native versus 43 donor roots. The
`tahoe_kmutil`, `tahoe_basesystem`, `tahoe_native_donors`,
`tahoe_extensions_donors` and `tahoe_driverkit_donors` core rows matched
their canonical hashes and were registered; the Tahoe OS cache also matched
and was registered. `tahoe_boot_donors` was produced with 134 files and
89,291,041 regular bytes but its row hash was
`cc52dedc2341adffe61164d15a35fb826b99f5587d7d15ccf09f67e5f26432a1`
rather than pinned
`02a2dd2a6f8d15f2d3bd8b812180e3893e5b224ccdb85230a004f7932932a794`.
Its manifest SHA-256 was
`04291f33a6384161bb2874402b409ceffcc69db026dd8fff18896b16a7d7c0e0`.
The producer stopped before linking this row; Recovery and the collection
builder were not attempted. The next inventory showed **17 missing, zero
mismatch, zero X299-bound** rows. All products were preserved on HAOBUILD;
ADATA was untouched. This is the tester's report, pending review of the
small text manifests. Do not edit the boot row's canonical hash to accept it.

**Follow-up third-stage run reported by dogansan:** With Graphics commit
`4128eca`, the producer reused the matching Tahoe rows, continued after the
boot mismatch and verified `tahoe_recovery_donors` at
`7e0517e90b972d1d60267359901092082cf43e53e4e54ac07c27b30fb6e330a8`
and `tahoe_kc_builder` at
`a8653d9b46c5fb90bca8625565558406549f3097d171c566ccb23ff0ba3c69ef`.
The boot role again yielded `cc52dedc2341adffe61164d15a35fb826b99f5587d7d15ccf09f67e5f26432a1`
and was not linked. The subsequent inventory was **15 missing, zero mismatch,
zero X299-bound repair inputs**. He reported making a four-record diagnostic
ZIP, but the ZIP itself has not yet been received; the printed SHA-256 values
for its donor recipe (`690dae2da24e07de40c96bae1dc04f502404befc30934bcef96f678dd43e4f91`)
and Preboot map (`ef5f63cf366babcafd80ff0813e7c1a668ef3816dc83c1f471120a9588fc8a19`)
match the local X299 source records. ADATA was untouched.

**Four-record comparison received 17 December:** Dogansan's diagnostic folder
was compared locally with the X299 boot-role record produced from the same
pinned `25G342` installer and `b3367205` HAO source. The recipe and Preboot
map are byte-identical. Both boot manifests list the same **134 paths**, the
same SHA-256 for **every file**, and identical fields except for `mode` on
**129 entries**: dogansan's extracted ZIP files are `0644`, while the local
X299 extraction gave them `0600`. Three source-tree files remain `0600` in
both manifests; the two generated BuildManifest files are `0644`. Both
`boot-build.json` records cite the same HAO source-file hashes, recipe, map,
and Tahoe BuildManifest SHA-256. The producer's `zip` extraction writes new
files with `open(..., 'xb')`, so those ZIP-source modes depend on the host's
process umask. HAO's `pipeline/lock.py` includes permission bits and the
manifest in the directory row hash. Reconstructing the row from the received
manifest and the matching file hashes reproduced dogansan's
`cc52dedc2341adffe61164d15a35fb826b99f5587d7d15ccf09f67e5f26432a1`
exactly; the local `0600` variant gives
`90ca020418ffa892225e7e175dbaf8868984604bae5d986b259a6cae5a7e5f40`.
This establishes the reason **those two local artifacts differ**. Neither
variant matches HAO's pinned `02a2dd2a...`; the pinned artifact's manifest is
not available here, so its remaining provenance difference has **not** been
established. Do not silently replace the upstream pin or claim either variant
is HAO's canonical artifact. The payload bytes are identical across the two
locally compared manifests, but their recorded install modes differ.

The exact row names and SHA-256 pins are in
[`canonical-input-hashes.json`](canonical-input-hashes.json). The producer
commands and accepted options must come from the **pinned** HAO source commit
`b3367205d7244fb4289a186cb487fea3f3a40235`. Check each resulting row
with `pipeline/lock.py` before using it. A local output with a different hash
is a **variant requiring a recorded source, input hashes and review**; editing
the row to claim it is the canonical asset is not verification.

## First producer run on the Tahoe host

Dogansan can begin with the 26B131 userspace producer. His complete IPSW is
already under `$HOME/z790-hao-work/downloads`. He selected the internal APFS
`/Volumes/HAOBUILD` volume for this input stage; it is **not** the ADATA SU630
installation target. After updating the public Graphics checkout, run this
on his Tahoe 25G429 host with the existing patched HAO checkout:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD /bin/sh \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/start_input_production.sh"
```

[`start_input_production.sh`](start_input_production.sh) checks the exact IPSW
SHA-256, pinned HAO commit, Z790 patch, Intel Tahoe host and APFS scratch
volume. It fetches the HAO-pinned blacktop `ipsw` **3.1.737** archive from
the URL and SHA-256 in `pipeline/release-classes.json` and
`pipeline/inputs/common/ipsw_tool`, then passes that archive to the producer
without changing the host's newer `ipsw`. The 3.1.758 version-check stop left
only empty `payload/` and `sources/` folders; this revision removes them
**only** if both are empty and no other file exists. It refuses to delete
any producer data. A successful run ends with `First source input complete`;
its output is in
`/Volumes/HAOBUILD/z790-hao-inputs/golden-gate-userspace-26B131`. If it
stops, send the exact command, its output, and the `build.json` status/error
if the producer had created that record. Do not copy this output into a
pinned HAO row until its hashes and provenance have been reviewed. The ADATA
remains untouched throughout this input-production stage. The reported
216 GiB free on HAOBUILD was for **this input stage**, not an approval to
assemble the final image there; the later image launcher's separate scratch
space guard still applies.

## Second run: register userspace and package the Intel kernel

After the first command reports `First source input complete`, update the
Graphics checkout and run **one command for two HAO input rows**:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/register_userspace_and_kernel.py"
```

[`register_userspace_and_kernel.py`](register_userspace_and_kernel.py) first
checks the completed producer record and independently hashes the full
`golden_gate_userspace` payload against HAO's locked
`060bd378064461f4778fb3c312dffc7f181a1a0d3f534bdf76fefb4ba7798038`.
It then attaches `filesystem.dmg` **read-only**, checks that its Intel kernel
has SHA-256 `3c9317518535791503970fbec322b9bba70e91f3a233536205ccd77b047ffc83`,
and runs HAO's `tools/kernel-foundation/make kernel`. It verifies that output
against the locked `darwin27_kernel` row and adds two symlinks under the
**local** HAO store, so the 23 GiB userspace payload remains on HAOBUILD.
Tracked source files, boot EFI, installed macOS and ADATA are not modified.
The output `Two HAO input rows verified` is this step's success marker. Send
the full output; if it stops, send the exact failure, without replacing an
existing artifact. In the same session, run the read-only inventory:

```sh
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/check_z790_input_rows.py" \
  --hao "$HOME/z790-hao-work/hao-patcher" --hash
```

It is expected to exit with status 1 while other input rows remain missing.
The observed 22 missing and zero mismatches match the expected two-row
reduction. Additional Tahoe donor and runtime rows remain separate work.

## Third run: produce the 25G342 Tahoe donor group

The next file-only producer groups **eight core HAO rows**: `tahoe_basesystem`,
`tahoe_kmutil`, `tahoe_kc_builder` and the five native, extensions, DriverKit,
boot and Recovery donor roles. It also checks and registers the Tahoe OS cache
needed to derive the native role and collection builder. Run on dogansan's
Tahoe 25G429 host after the two Golden Gate rows above are present:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/produce_tahoe_donors.py"
```

[`produce_tahoe_donors.py`](produce_tahoe_donors.py) verifies the complete
25G342 `InstallAssistant.pkg` and matching KDK by their published SHA-256
values. If either file has another location, pass its exact path with
`--installer` or `--kdk`; the same hash check still applies. The script checks
the pinned HAO source and APFS scratch location, requires at
least 80 GiB free, and reads the already registered 26B131 userspace. It
lists the Rosetta x86_64 cache, compiles HAO's `ripatch`, mounts the Golden
Gate System image read-only, and runs HAO's target-first `donor-inputs` with
the exact `intel-donors.json` recipe. It then verifies each Tahoe result
against HAO's canonical input pin **before** adding a link to the local HAO
store. It refuses to overwrite an existing output or different store item;
if a producer stops, preserve the partial folder and send the full output
plus its `report.txt` when present. It does not write an image, EFI, snapshot
or physical disk. The ADATA remains untouched.

On a clean continuation from 22 missing rows, eight matching core rows would
leave **14 missing**. This is a target for interpreting the next inventory,
not an installation authorization. The private donor payload and any KDK
content must remain on dogansan's Tahoe host. Record the observed hashes and
inventory here before issuing the next build stage. After the producer prints
`Eight core Tahoe input rows plus the OS cache verified`, run:

```sh
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/check_z790_input_rows.py" \
  --hao "$HOME/z790-hao-work/hao-patcher" --hash
```

Its exit status remains 1 while the other rows are absent. Send the complete
producer and inventory output, and `report.txt` from
`/Volumes/HAOBUILD/z790-hao-inputs/donor-inputs-25G342-26B131` if extraction
reports a missing requirement.

### Boot donor mismatch: preserve and compare

The first third-stage run stopped at the boot-donor hash above. A revised
producer now continues independent Recovery and Tahoe collection-builder
roles even when a boot role does not match; it still refuses to link a
mismatching row and exits nonzero after reporting all unresolved roles. Pull
the latest Graphics revision and rerun the same `produce_tahoe_donors.py`
command. Completed products are checked and reused; the mismatching boot
folder is preserved. Then run the input inventory again.

For diagnosis, package **only four small text records** with:

```sh
Z790_SCRATCH=/Volumes/HAOBUILD python3 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/collect_tahoe_boot_diagnostics.py"
```

The new `z790-tahoe-boot-diagnostics.zip` in
`/Volumes/HAOBUILD/z790-hao-inputs` contains the donor recipe, Preboot map,
boot-role manifest and build record. It contains no EFI, installer, KDK or
Apple binary payload. Compare those records with the same pinned Tahoe and
Golden Gate inputs before deciding whether the difference is source selection,
metadata or a distinct release variant. No physical deployment should be
started from a boot role that failed its pinned check.

## Fourth run: build four independent HAO helpers

This batch can proceed while the boot-role variant is being reviewed. On the
same Intel Tahoe 25G429 host, pull the Graphics update and run:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/produce_hao_helpers.py"
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/check_z790_input_rows.py" \
  --hao "$HOME/z790-hao-work/hao-patcher" --hash
```

[`produce_hao_helpers.py`](produce_hao_helpers.py) invokes HAO's pinned
`tools/asset-build/asset-build` separately for `display_state_shim`,
`corewifi_compat`, `windowserver_filter_shim` and
`corespotlight_compat_shim`. It hashes each resulting dylib against its HAO
row **before** adding a store link, retains successful products if another
helper fails, and never overwrites an existing product. The producer needs
working Xcode/command-line compiler tools on the Tahoe host; a locally built
binary that differs from the HAO pin is reported and left unlinked. Its only
output folder is `/Volumes/HAOBUILD/z790-hao-inputs`; no image, EFI, snapshot
or physical disk is a target. The following inventory exits nonzero while
other rows are missing; send both outputs, including exact stopped-row text.
Do not rebuild the eight previously checked Tahoe rows for this step.

## Fifth run: activate and register the five verified local variants

The fourth producer already left the four compiled helpers on HAOBUILD. The
boot-donor role is also there. **Do not rerun those builds.** Pull the Graphics
update, perform the read-only verification, then activate the reviewed local
variant in the separate HAO source checkout and register the five existing
products:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/activate_verified_variants.py"
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/activate_verified_variants.py" --apply
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/check_z790_input_rows.py" \
  --hao "$HOME/z790-hao-work/hao-patcher" --hash
cd "$HOME/z790-hao-work/hao-patcher"
python3.14 -I pipeline/patches.py check
```

The activation checks all five full product hashes, the exact old HAO pins,
the 134-entry boot role, and that no store destination contains a different
product **before** changing the local HAO checkout. It updates only five
input lock rows and the display shim edit expectation, marks the two affected
patches as needing physical validation, and creates five store links to the
verified HAOBUILD products. HAO's historical `pipeline/images.json` records
remain unchanged. The resulting source difference is visible with
`git -C "$HOME/z790-hao-work/hao-patcher" diff`; it is a named Z790 variant,
not an assertion that the older HAO release pin has been reproduced.
No installed macOS, boot EFI, APFS snapshot, image or physical disk is a target.
If all five rows register, dogansan's inventory should move from **15 to 10
missing**, with zero mismatches; it remains a failed installation gate until
the remaining inputs and final BootKC are prepared. The two affected patches
are explicitly unvalidated for this variant until a physical boot proves them.

## Sixth run: obtain the five builder-support inputs in one batch

After the five variants register, run the following on the same Tahoe host.
It reuses the already checked OpenCore 1.0.5 archive, downloads only missing
SHA-256-pinned Python archives and thirteen pinned PyPI wheels, assembles the
Python site using HAO's own producer, and rebuilds the exact OCLP source tar
with HAO's producer. Each independent row is registered only on an exact
match to the unmodified HAO pin. Successful downloads and products remain
available if another row fails, so a retry does not repeat completed work.

```sh
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/produce_builder_support.py"
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/check_z790_input_rows.py" \
  --hao "$HOME/z790-hao-work/hao-patcher" --hash
```

[`produce_builder_support.py`](produce_builder_support.py) checks the source
commit, Intel Tahoe host, APFS scratch location, every HTTPS download and
every HAO row hash. It may clone upstream OCLP source to produce the exact
`oclp_source` tar; that is the longest part of this batch. The 13 wheels are
inputs to one core `python_site` row. This stage writes downloaded and
generated files only on HAOBUILD and links matching rows into the local HAO
store. It has no image, EFI, snapshot or physical-disk target. If all five
core support rows pass after the five variant rows, the inventory should move
from **15 to 5 missing**; those five are `codeid_carrier`, `hao_runtime` and
the three BootKC-dependent repair rows. If a pinned support hash differs,
keep that product separate and send the full output; do not edit the pin.

## Seventh run: code identity and runtime support

These are the remaining two inputs that do not depend on a linked Z790
BootKC. **The archive URL pinned by HAO's `release-classes.json` currently
returns HTTP 404** (checked 17 December). The initial X299 build solved
that gap with a locally generated, source-identified `5a7d3fc` archive and
payload. The [public archive](assets/hao-runtime-26B131-5a7d3fc49758-public.tar.gz)
contains HAO-owned binaries, generators and zeroed stub skeletons, with no
completed Apple stubs or modified dyld. Its SHA-256 is
`1f3b080664321981ed176d18ccdd152e3687c46943e0e127a2686c8d5d801935`.
Its archive, payload-manifest and runtime row hashes differ from HAO's
unavailable canonical asset. Those differences are named in
[`runtime-support-variant.json`](runtime-support-variant.json).
The archive has no external interface units, prebuilt ABI thunks or Swift
async provider; AOT was omitted in the initial X299 build. The [X299 build
record](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md#produce-and-register-the-x299-inputs)
reports 2,905 payload files, 963 embedded programs and a physical boot.
This establishes a first-boot candidate, not equivalent app compatibility
or a Z790 physical result.

On dogansan's Intel Tahoe host, the next public producer checks this archive,
uses HAO's own `place` and `make-on-mac` to regenerate the Apple-derived
runtime files from his 26B131 images, and requires the complete payload to
hash to the X299 variant `7ebd3912...`. It independently builds CodeID
from the pinned `5a7d3fc` source and accepts only HAO's original hash or
the measured X299 variant `09790685...`. It records the variant source
changes in his separate HAO checkout. Run this batch and the hashed inventory:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/activate_x299_runtime_variant.py"
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/check_z790_input_rows.py" \
  --hao "$HOME/z790-hao-work/hao-patcher" --hash
```

[`activate_x299_runtime_variant.py`](activate_x299_runtime_variant.py) checks
the Tahoe host, pinned HAO source and APFS scratch. It checks every input and
both resulting HAO row hashes; a mismatch is kept for review. It does not
write an image, boot EFI, APFS snapshot or physical disk. With both rows
verified, only the three BootKC-dependent repair rows should remain.
The first run on dogansan's Tahoe host stopped while an unprivileged HAO
`make-on-mac` copied the System image's root-owned, setuid
`security_authtrampoline`; the independent CodeID clone omitted historical
commit `5a7d3fc` from its default fetch. The corrected wrapper now invokes
HAO's existing `make-on-mac` through local `sudo` (HAO drops back to the
invoking user for its runtime tool), uses a fresh scratch work directory so a
half-copied root view is not reused, and explicitly fetches the pinned
Runtime source commit before checkout. Run the wrapper above as the ordinary
Tahoe user and enter the administrator password **only in that Terminal**.
It resumes the existing partial Runtime payload; do not delete the payload,
scratch inputs or ADATA. The CodeID source checkout left by the failed run
is also reused. In dogansan's 17 December run, CodeID registered at
`09790685...` and HAO generated all 2,905 Runtime files with zero missing
or changed content. The inventory at that moment was **3 missing, 2 mismatched**:
the Runtime row and the native Tahoe donor row differed from their pinned hashes.
The three missing rows are BootKC-dependent.

## Eighth run: reconcile the two proven metadata differences

The X299 Runtime row hash covers every entry's path, content **and mode**.
The [published Runtime ledger](runtime-row-lines.txt) contains the exact
2,923 hash-input lines from the source-built X299 Runtime, excluding only
post-boot AOT. The ledger hashes to `7ebd3912...` itself and contains
hashes and paths, no Apple binary content. A local reconstruction from the
public Runtime archive plus the X299-generated stubs and dyld has identical
entries and bytes, but 26 extracted entries have different permissions.
Correcting only those 26 modes reproduces the X299 row hash exactly. On
dogansan's Tahoe host, the guard found 27 mode differences, no missing or
extra entries and no content differences. It corrected those 27 modes and
the entire Runtime row matched `7ebd3912...`.

The HAO store's `tahoe_native_donors` path is a symlink to his APFS scratch
product. HAO's hash excludes `build.json` but includes Finder's `.DS_Store`
at every depth. Dogansan found Finder files in the root and several nested
payload folders. Excluding only the root file did **not** restore the donor
hash, so the first guard correctly left the donor untouched. The updated
[guarded reconciler](reconcile_runtime_and_native.py) enumerates all
`.DS_Store` files in this donor tree and computes the hypothetical hash with
only those files excluded. It moves them to a separate quarantine directory
only if that hash equals HAO's original `b29646a7...` pin. It never changes
donor file content. Any other difference stops the donor row for review.

Run this **as the ordinary Tahoe user**, with no `sudo` and no repeat of the
453-second Runtime producer:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/reconcile_runtime_and_native.py" --repair
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/check_z790_input_rows.py" \
  --hao "$HOME/z790-hao-work/hao-patcher" --hash
```

Expected next inventory, only if both exact comparisons pass: **3 missing,
0 mismatch, 0 X299-bound repair inputs**. Send the complete output if it
differs. This stage uses only the local HAO store and scratch product; it
does not touch an image, EFI, snapshot or the ADATA.

The final [`check_z790_kit.py`](check_z790_kit.py) gate accepts only the
published canonical hashes or the exact source-identified runtime and CodeID
variant hashes; it still checks the payload bytes and rejects any other pin.
Share the complete output if either producer stops. The older
[`produce_runtime_support.py`](produce_runtime_support.py) remains available
for the original HAO archive if its **exact** pinned bytes are obtained; it
does not accept the X299 variant.

## Ninth run: build and record the nonbootable Z790 BootKC

Dogansan reported that `reconcile_runtime_and_native.py --repair` matched
the 2,923-entry Runtime manifest and quarantined six nested Finder
`.DS_Store` files only after the remaining donor row matched HAO's exact
`b29646a7bd3ece9ae72213911848a7012f5eae72fa7e05b1c3454c74619b547b`
hash without them. The full `--hash` inventory then showed **3 missing,
0 mismatches, 0 X299-bound repair inputs**. This is his Tahoe-host report;
the private store has not been independently read here. The ADATA was not used.

The next command stages HAO's **two-patch `dev-z790-bootstrap` kit** from his
22 checked input rows and private Z790 reference, then assembles a **100 GiB
regular image file** and checks the resulting BootKC. The bootstrap image
lacks the three kernel repairs and **must not be deployed or booted**. Its
purpose is to supply the measured collection for those producers. The
launcher has no disk argument and does not call `hao install`, `diskutil
eraseDisk`, or an EFI copier. It requires a separate mounted APFS build
volume with at least 240 GiB free, 15 GiB on the input volume and 20 GiB on
the Tahoe store. Dogansan created `/Volumes/HAOIMG`, a dedicated NVMe APFS
build volume with a reported 402 GiB free; the launcher checks its current
space before using it. `/Volumes/HAOBUILD` holds the inputs. The
ADATA SU630 is not a build or installation target in this run.

On dogansan's Intel Tahoe 25G429 host, run as the normal user:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_BUILD_VOLUME=/Volumes/HAOIMG Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/build_z790_bootstrap.py"
```

The launcher rechecks all 22 present core rows and the private reference
against HAO's lock, requires precisely the three repair rows to be absent,
and refuses an existing output folder. HAO's default store-volume disk
guard assumes the kit is stored there. The launcher checks the actual APFS
build and input volumes, then sets `KIT_ON_DRIVE` to the input volume and
the HAO store floor to zero for this **kit-only** staging run; it separately
requires 20 GiB free on the store. HAO's `golden-run --stage-kit
--link-on-target` makes the kit without a VM. HAO's
`golden-assemble.sh` then runs under `sudo` with **no `--disk` argument**,
so `kit.py` renders a file target. The administrator password is entered
only in dogansan's Terminal. The command keeps `stage.log`, `assemble.log`,
the kit, HAO build records and `bootstrap-evidence.json` under
`/Volumes/HAOIMG/z790-hao-bootstrap-26B131`; it preserves a failed run for
diagnosis instead of silently retrying. Do not send the kit, image, private
EFI or logs containing identifiers publicly. Send the final evidence JSON
and the last error lines if it stops. A successful final line is
`Bootstrap BootKC ready for the three repair producers; ADATA was not used.`

This command has only been checked statically here. Its result and the
collection SHA-256 must come from dogansan's Tahoe system before the repair
commands are pinned. A successful bootstrap is **not** a bootable Z790 image.

**First bootstrap attempt, 17 December:** Dogansan's new `/Volumes/HAOIMG`
volume passed the 402 GiB free-space check. The launcher stopped before
creating its output folder because it compared `pipeline/golden-run` with
unmodified upstream `HEAD`, overlooking the published Z790
`board_reference` patch. This launcher revision checks that the full
`golden-run` diff against the pinned HAO commit is **exactly** the diff in
`hao-source-26b131.patch`; it still requires the assembler script to be
unmodified upstream. This was a preflight error, not an image-build failure;
no bootstrap file or ADATA change resulted.

**Second bootstrap attempt:** After the patch-aware check, dogansan's Git
configuration printed eight-character blob hashes in the diff header, while
the public patch records seven. The two diffs were otherwise identical.
The launcher now explicitly requests `--abbrev=7`; this comparison passed
locally with Git defaults set to 7, 8 and 12 characters. His run again
stopped before creating the bootstrap output folder.

**Third bootstrap attempt:** At Graphics commit `ba7d85c`, HAO began staging
but `inputs.sh` needed `kdk` and `fl` in addition to the 25 core rows. The
25G342 KDK at SHA-256 `219f27c7e039b6ab3426496e0d5852d55a31d00b3d3984d855cba04377c5dba0`
was registered by dogansan and passed HAO's lock check. His source-built
`fl` had SHA-256 `8c40ed1edb2d7adc5ecd3d23f25e1696100ae90b90f27cf78157aca5fd3277fd`,
exactly matching the retained X299 build, while the HAO release row pins
`b4fb876f0d60f5f63c274fa9115be1196575b0f5f1037fa94b23f53ca8f7140e`.
The source-built binary is not relabelled as that release asset. HAO also
stages `psp_2.0.5` for this OCLP revision. The launcher now hashes all three
support rows *before* creating an attempt folder. The partial folder from
this attempt is preserved, and no ADATA write occurred.

To continue on dogansan's Tahoe host, use the already produced
`/Volumes/HAOBUILD/z790-hao-inputs/hao-helper-fl/fl`. The public
[`activate_fl_variant.py`](activate_fl_variant.py) checks its SHA-256,
original HAO `fl.c` and entitlement source hashes, both Mach-O architectures,
signature and firmlink entitlement before changing only the local HAO `fl`
lock and adding a store symlink. The exact variant is also recorded in the
X299 patch. Run the guarded check and then registration:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/activate_fl_variant.py"
Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/activate_fl_variant.py" --apply
```

The existing KDK and `psp_2.0.5` row must pass the same preflight. If only
`psp_2.0.5` is missing, obtain HAO's pinned
[PatcherSupportPkg 2.0.5 archive](https://github.com/dortania/PatcherSupportPkg/releases/download/2.0.5/Universal-Binaries.dmg)
and register it without changing its lock hash:

```sh
Z790_HAO="$HOME/z790-hao-work/hao-patcher"
Z790_PSP="$Z790_HAO/store/inputs/psp-2.0.5/Universal-Binaries.dmg"
if [ ! -e "$Z790_PSP" ]; then
  mkdir -p "$(dirname "$Z790_PSP")"
  curl -fL --retry 3 'https://github.com/dortania/PatcherSupportPkg/releases/download/2.0.5/Universal-Binaries.dmg' -o "$Z790_PSP.part"
  echo "1c290781bc726759ff37a110ffcb7182a6c6fd3d8ebce112d134d482c8de52a3  $Z790_PSP.part" | shasum -a 256 -c -
  mv "$Z790_PSP.part" "$Z790_PSP"
fi
echo "1c290781bc726759ff37a110ffcb7182a6c6fd3d8ebce112d134d482c8de52a3  $Z790_PSP" | shasum -a 256 -c -
```

Run the bootstrap in a *fresh, named* folder; `--attempt fl-variant-1`
preserves the prior partial folder rather than deleting or reusing it:

```sh
Z790_BUILD_VOLUME=/Volumes/HAOIMG Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/build_z790_bootstrap.py" \
  --attempt fl-variant-1
```

The new output is under `/Volumes/HAOIMG/z790-hao-bootstrap-26B131-fl-variant-1`.
The original path and all prior logs remain intact. A successful result is
still only a **nonbootable file-backed bootstrap** for measuring its BootKC.

**Fourth bootstrap attempt:** Dogansan registered the checked `fl` variant
and PatcherSupportPkg 2.0.5. HAO passed `kdk`, `fl`, PatcherSupportPkg and
Python staging, then refused the `codeid_carrier` copy because its HAO store
path was a *directory symlink*. HAO's `lock.py stage` uses `cp -Rpc` for a
folder; macOS preserves a root symlink in that copy, and HAO then correctly
rejects the copy as “not a folder.” Other Z790 producers also registered
folder rows through root symlinks, so fixing only CodeID would leave the
same failure waiting at another row. The `fl-variant-1` attempt folder and
ADATA remain unchanged.

The guarded [`normalize_stage_row_paths.py`](normalize_stage_row_paths.py)
checks every bootstrap row and the private reference, resolves **only root
directory symlinks**, verifies the original and resolved folder against the
same HAO hash and structural rules, then changes only the local row's path
text to the existing real directory. It does not move, copy or alter any
artifact, change any input hash, or write an image or EFI. The bootstrap
launcher now refuses a directory-symlink row before creating a folder.

On dogansan's Tahoe host, run the read-only review and then the guarded
path update. A new named attempt preserves both earlier folders:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_ROWS="$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/normalize_stage_row_paths.py"
python3.14 -I "$Z790_ROWS"
python3.14 -I "$Z790_ROWS" --apply
Z790_BUILD_VOLUME=/Volumes/HAOIMG Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/build_z790_bootstrap.py" \
  --attempt direct-rows-1
```

The output is `/Volumes/HAOIMG/z790-hao-bootstrap-26B131-direct-rows-1`.
Report the exact preflight stop if any row no longer matches; do not retarget
or overwrite a mismatched input by hand. A successful bootstrap remains
nonbootable until the Z790-specific repairs are produced and checked.

**Fifth attempt, transient cryptex detach:** Dogansan reports that all seven
directory rows normalized, `--stage-kit` passed, and assembly created the
100 GiB file image. `02-golden-gate-userspace/kc-hook.sh` reached
`cryptex.py:new_image`; `hdiutil detach /dev/disk32` returned busy (16) after
formatting the raw OS image. He detached the two leftover images and preserved
the stopped attempt. This does not establish a BootKC or a bootable image.
The published Z790 source patch now retries only status 16, up to seven
additional attempts three seconds apart, at all three cryptex detach sites.
It does not force-detach a possibly active image; any persistent busy or
other error remains fatal and logged. The guarded launcher checks that the
HAO cryptex source exactly matches this public patch before staging.

For dogansan's **already patched** HAO checkout, apply only the incremental
delta and use a new attempt name. A fresh clone uses the complete canonical
`hao-source-26b131.patch` and must not also apply the incremental delta:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_HAO="$HOME/z790-hao-work/hao-patcher"
Z790_RETRY="$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/hao-cryptex-detach-retry.patch"
git -C "$Z790_HAO" apply --check "$Z790_RETRY"
git -C "$Z790_HAO" apply "$Z790_RETRY"
Z790_BUILD_VOLUME=/Volumes/HAOIMG Z790_SCRATCH=/Volumes/HAOBUILD python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/build_z790_bootstrap.py" \
  --attempt cryptex-retry-1
```

The output will be
`/Volumes/HAOIMG/z790-hao-bootstrap-26B131-cryptex-retry-1`.
Keep the previous partial folder for diagnosis. Neither the source delta nor
this launcher writes the ADATA SU630.

**Completed bootstrap reported by dogansan:** With Graphics commit `458c2af`
and the incremental cryptex retry applied, the named `cryptex-retry-1` run
completed. The 100 GiB file image was assembled and detached; the BootKC is
68,108,288 bytes with SHA-256
`ac43e1fe47a5debbeaae645f966df3d9a892dd91ccaee5b51e6a981e129a87db`.
The [sanitized report](bootstrap-report-20261217.json) records the kit and
assembly hashes. This is a **nonbootable bootstrap**; no ADATA write or physical
test has occurred. The reported hashes are independently rechecked from
dogansan's local files by the next producer.

## Tenth run: derive all three Z790 kernel-repair inputs

On dogansan's Tahoe `25G429` host, after the completed bootstrap above, run
the following as the normal user. The producer uses the staged 25G342 KDK
from that very kit, the registered 26B131 kernel and read-only RosettaOS
cache, and that bootstrap's measured BootKC:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/produce_z790_kernel_repairs.py" \
  --attempt repair-1
```

The script runs HAO `kdk-donors`, `complete-profile`, `commpage-kext`,
`build-repairs`, `repair-binding profile` and `repair-binding bind` in order.
It checks the IntelCommpage signature and tests the binding against the same
reference collection. Only after every producer succeeds does it register
`intel_commpage_abi`, `kernel_repair_efi` and `kernel_repair_binding` in the
local HAO input table, preserving the original row text for recovery. A stopped
run retains its log and artifacts. Use a new `--attempt` value for another
run; do not overwrite a partial one. The output evidence reports all three
local row hashes. This is still a file-only source-production step and never
targets the ADATA SU630.

Dogansan reports that this command completed on his Tahoe host: the
`binding_selftest` passed and all three rows now match the exact hashes in
[`kernel-repair-report-20261218.json`](kernel-repair-report-20261218.json).
The subsequent `check_z790_input_rows.py --hash` reported **0 missing,
0 mismatch and 0 X299-bound repair inputs**. These are his physical host
results. At this checkpoint, the final image had not yet been assembled;
the later `final-3` report is recorded below. No physical boot is verified.

## Eleventh run: assemble and check the final file image

On that same Tahoe `25G429` host, keep `/Volumes/HAOIMG` as the dedicated
APFS file-build volume and `/Volumes/HAOBUILD` as the input scratch volume.
Run the following as the regular user, without a disk target:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
Z790_BUILD_VOLUME=/Volumes/HAOIMG Z790_SCRATCH=/Volumes/HAOBUILD \
  python3.14 -I \
  "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/build_z790_final.py" \
  --attempt final-1
```

The builder checks the pinned HAO changes and all staged inputs, including
the three local repair variants, before assembling. The four optional cache
patches are skipped for this first boot; the other 13 patches must match
HAO's planned order exactly. It stages the kit, rechecks it, builds a
**100 GiB regular image file** with HAO, then checks the image-generated EFI
manifest, `ocvalidate`, its final BootKC SHA-256, the `hao-opencore` binder
record and the IntelCommpage binary hash. On success it writes
`/Volumes/HAOIMG/z790-hao-final-26B131-final-1/final-evidence.json`.
The image SHA-256 is included so the future ADATA write can be checked
against the exact file built here. This command has **no physical disk
argument** and does not change the ADATA or its EFI. If it stops, send the
last lines of the named log and preserve the attempt directory; a fresh run
uses another `--attempt` value after the specific cause is corrected.

### Final-1 Z790 target-data correction

Dogansan's `final-1` assembled through the OpenCore post and stopped at its
reason check. The original published HAO target had `"platform_data": {}`,
although [`z790-target-audit.json`](z790-target-audit.json) already held
32 Z790 reasons and exact file inventories for the six-kext stage. The
current seven-kext candidate records 33 reasons, including the Language
Chooser NVRAM deletion. HAO passes `platform_data` into each post as
`HAO_TARGET_DATA`, so the correction
belongs in the Z790 target, not in HAO's global reason table. The canonical
[`hao-source-26b131.patch`](../hao-source-26b131.patch) now includes that
target data for a clean checkout. For an existing patched checkout, install
exactly the same data with the guarded sync command:

```sh
git -C "$HOME/z790-hao-work/HAO-Graphics-Stacks" pull --ff-only
python3 "$HOME/z790-hao-work/HAO-Graphics-Stacks/ports/z790-navi21/firstboot/sync_z790_target_data.py" \
  --hao "$HOME/z790-hao-work/hao-patcher"
df -h /Volumes/HAOIMG /Volumes/HAOBUILD
```

The sync checks the pinned HAO commit, the published audit hash and every
other target field. It refuses to overwrite different local target data.
`build_z790_final.py` now checks the target before staging, and
`check_z790_kit.py` checks the staged `target-data.json` before assembly. HAO
cannot resume this failed attempt at its `posts` step because that post
already started; its resume guard explicitly refuses such a partial post.
Preserve `final-1` as evidence. At that point the next suggested attempt was
`final-2`; the subsequently completed run was `final-3` (see the [current
evidence](final-evidence-reported-20261218.json)). The already produced donor,
runtime and kernel-repair input rows remained in place; only staging and image
assembly repeated. **Neither command wrote the ADATA SU630.** If `HAOIMG`
has less than 240 GiB free, stop and inspect the failed attempt's mounts and
logs before retiring its file image; do not delete any folder by an assumed
`diskN` number.

## Input provenance reference

| Stage | Core input rows | Producer or source | Binding |
| --- | --- | --- | --- |
| Register obtained files | `opencore_release`, `python_x86_64`, `python_arm64` | Verified versioned release archives. OpenCore 1.0.5 was already used for the EFI checks; its HAO input row may still be absent. | No |
| Builder support | `oclp_source`, `python_site` | HAO `tools/asset-build` / `pipeline/unpack/build-tools` and `pipeline/python-site`; these are source-built or assembled support inputs. | No |
| Tahoe 25G342 extraction | `tahoe_basesystem`, `tahoe_kmutil`, `tahoe_kc_builder` | `pipeline/unpack/donor-inputs` extracts the first two from the complete installer. `pipeline/unpack/kc-builder` cuts the collection builder from the Tahoe OS cache with the pinned cache extractor. | No |
| Tahoe donor roles | `tahoe_native_donors`, `tahoe_extensions_donors`, `tahoe_boot_donors`, `tahoe_driverkit_donors`, `tahoe_recovery_donors` | `pipeline/unpack/donor-inputs` followed by `tools/tahoe-donors/make`, using the pinned `intel-donors.json` recipe, KDK and target image inventory. Use the unmodified Tahoe extension role for this first build; the X299 Radeon VII overlay is not its source. | No |
| Golden Gate 26B131 extraction | `darwin27_kernel`, `golden_gate_userspace` | `tools/kernel-foundation/make kernel` and `patches/golden-gate-userspace/build/make` from the exact IPSW. | No |
| HAO helpers | `display_state_shim`, `corewifi_compat`, `codeid_carrier`, `windowserver_filter_shim`, `corespotlight_compat_shim` | `tools/asset-build/asset-build ROW OUT` from pinned source and the required Xcode/toolchain. Its hash comparison may reject a locally built variant; record the actual hash and producer rather than silently substituting X299 output. | No |
| Runtime | `hao_runtime` | `hao-runtime` source with the 26B131 System root and x86_64 cache. Its payload manifest must verify every file. The local X299 variant has not been established as the pinned release asset. | No |
| Tracked helper | `display_install_helper` | HAO source file; this row has remained present in every reported inventory. | No |
| Bootstrap collection and repairs | `kernel_repair_efi`, `kernel_repair_binding`, `intel_commpage_abi` | First link the nonbootable `dev-z790-bootstrap` BootKC from the actual prepared inputs. Then run HAO `kernel-fixes complete-profile`, `commpage-kext`, `build-repairs`, and `repair-binding profile` against that collection and the exact Tahoe donors. Finally HAO must bind the result to the **final image's** BootKC. | Collection-specific; reuse across boards is possible **only if HAO verifies the collection members and metadata constraints**, not from a matching filename or board name. |

## The build order

1. On dogansan's Tahoe host, retain the successful 22-row input inventory
   and private reference. The three repair rows remain missing until a
   collection is linked. Keep private SMBIOS data on that host.
2. Link a **nonbootable** `dev-z790-bootstrap` collection using the patched
   HAO source. The set deliberately excludes the three repair rows. Record the
   resulting BootKC SHA-256 and its source/assembly record. Merely staging a
   kit without a linked BootKC does not satisfy this step.
3. Generate the three repair rows from **that** collection and record the
   reference collection SHA-256 in the repair and binding records. Check that
   the binding profile, repair artifact and IntelCommpage ABI refer to the same
   collection and header. A previous X299 artifact is not automatically wrong
   because it came from another motherboard: HAO's binding check may accept it
   if the actual collection members match and only its documented metadata
   differs. Its path alone proves nothing; the binder's positive result is
   the gate. If it refuses, regenerate the repairs from this collection.
4. Stage the final `z790-navi21-26B131` kit and assemble a **100 GiB file-backed
   image**. Check the image's final BootKC and HAO's per-image repair binding,
   then validate the **image-generated** EFI and compare the exact EFI copied
   to any future test drive with `verify_exact_efi.py`. A passing base EFI
   check is not a passing final EFI check.
5. Only after a bootable image and matching EFI exist, test the dedicated
   ADATA SU630. Recheck its physical model, serial, capacity and backup before
   any whole-disk erase. The 256 GB USB flash drive is excluded for this
   first test. The generated EFI includes `-radvesa`; dogansan may use a
   separately validated copy without it for the first attempt, keeping the
   generated EFI accessible as fallback. GPU acceleration is a later test.

## Current evidence and stop point

The published HAO patch and EFI path pass offline checks. The local X299
workspace is not the Z790 build host. Dogansan's Tahoe host completed the
bootstrap and all three kernel-repair producers, with all **25 core rows
present** and zero mismatches. His `final-3` run then reported a completed
100 GiB file image, `binder` mode and matching final EFI. The [exact JSON
received](final-evidence-reported-20261218.json) matches his pasted fields
and has SHA-256 `9ff0dbb35f12c6a6e008167a9b1632298e9de3dbf9fbc9b93c82fc96847469ba`.
The image itself remains on his Tahoe host and has not been read here. His
fresh `diskutil` output identified the intended ADATA SU630 as an internal,
physical 240,057,409,536-byte SATA SSD with 512-byte sectors, then `disk2`.
Its old Windows and Ubuntu partitions were present before transfer. Dogansan
reports that the
[read-only ADATA preflight](../BUILD-PATH.md#read-only-adata-write-preflight-on-dogansans-tahoe-host)
passed, including the image and backup hashes and separate physical source
disks. The [guarded whole-disk transfer](../BUILD-PATH.md#historical-final-3-write-to-the-dedicated-adata)
then completed: 100 GiB written and read back with the expected SHA-256,
GPT relocated to the 240,057,409,536-byte drive, APFS expanded to
239,847,653,376 bytes, and all 428 substantive EFI files compared equal.
The [sanitized report](physical-transfer-reported-20261218.json) records
these Tahoe-host results. The later physical boot reached WindowServer and
failed in CoreDisplay; no Finder boot or RX 6800 XT display result exists yet.

Relevant upstream source: [HAO input preparation](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/docs/inputs.md),
[Intel donor extraction](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/pipeline/unpack/README.md),
[kernel repair chain](https://github.com/lythka/hao-patcher/blob/b3367205d7244fb4289a186cb487fea3f3a40235/tools/kernel-fixes/README.md).
