# Offline Polaris and Vega 10 roles for HAO `26B131`

This procedure builds a **local Apple-derived userspace overlay** from Tahoe
`25G342`, then packages it as a new HAO extensions role. It can be selected
by a board-specific Golden Gate recipe. It does not publish Apple's binaries,
create a universal EFI, build a complete image, or establish a physical GPU
result. The tested local role outputs and exact hashes are recorded for
[Polaris](../evidence/polaris-userspace-hao-role-offline-25g342.json) and
[Vega 10](../evidence/vega10-userspace-hao-role-offline-25g342.json).

| Family | Effective PCI IDs in first candidate | Metal / OpenGL family | Kernel members to verify in the final BootKC |
| --- | --- | --- | --- |
| `polaris-67xx` | `1002:67df`, `67ef`, `67ff`, `67e3` | Bronze / X4000 | `AMDRadeonX4000`, `AMD9500Controller`, `AMDRadeonX4000HWServices` |
| `vega10-687f` | `1002:687f` | X5000 | `AMDRadeonX5000`, `AMD10000Controller`, `AMDRadeonX5000HWServices` |

Retail card names do not establish an effective PCI ID. Check the original
and effective IDs, revision, and any OpenCore spoof first. Vega 10 is distinct
from Radeon VII (Vega 20). These roles are separate from Navi 21 and Navi 23.

## 1. Build the userspace overlay on Tahoe

Use a clean `HAO-Graphics-Stacks` checkout, a **separate local HAO checkout**
with a recipe and EFI for the target board, the pinned `25G342` KDK/installer
inputs, and Python 3.12. `DONOR_EXT` is the complete `25G342` Tahoe
`System/Library/Extensions` shell from the HAO donor extraction; `CACHE` is
the same build's `os-cache` containing `dyld_shared_cache_x86_64h` and
`SystemVersion.plist`. `STOCK_ROLE` is the matching HAO Tahoe extensions
artifact before adding a GPU overlay. All outputs below are new local paths.

```sh
GRAPHICS=/path/to/HAO-Graphics-Stacks
HAO=/path/to/your/board-specific/hao-patcher
WORK=/path/to/new/local/amd-test
PY=/path/to/python3.12
DONOR_EXT=/path/to/25G342/System/Library/Extensions
CACHE=/path/to/25G342/os-cache
STOCK_ROLE=/path/to/25G342/stock-hao-extensions-role
FAMILY=polaris-67xx              # use vega10-687f for Vega 56/64
mkdir -p "$WORK"
"$PY" -B "$GRAPHICS/tools/amd_legacy_overlay.py" \
  --family "$FAMILY" --donor-extensions "$DONOR_EXT" \
  --cache "$CACHE" \
  --extractor "$HAO/tools/cache-dylib/cache_dylib.py" \
  --python "$PY" --out "$WORK/$FAMILY-userspace"
```

If the donor extraction lacks the `AMDShared.bundle` shell, pass
`--amdshared-template /path/to/complete/25G342/System/Library/Extensions/AMDShared.bundle`
from the **same** installer tree. The tool checks the shell's exact Info.plist
hash. It refuses a different cache build or extractor/checker revision.

The overlay holds five local bundles: the family's Metal and OpenGL bundle,
`AMDRadeonX5000Shared`, `AMDShared`, and `AMDRadeonVADriver2`. It extracts
eight cache images, corrects the two verified `x86_64h` subtypes, signs the
Mach-O files and bundles locally, and checks AMD linked dependencies. For
Polaris only, the pinned extractor drops an empty Bronze section header but
leaves 362 symbol indices referring to the original section numbers. The
builder permits an address-based correction only for the exact checked
`25G342` extraction hash; any other image stops. This is a local repair of
the extracted file, not a Metal/graphics success claim.

## 2. Package an HAO extensions role

Use a distinct role name and output directory for each family. Set `ROW` to
`tahoe_polaris_67xx_extensions_donors` for Polaris or
`tahoe_vega10_687f_extensions_donors` for Vega 10. The builder validates
every entry of the stock role against its manifest, compares all five bundle
trees, permits exactly eight new and seven modified files, and checks the
resulting signatures. It leaves the stock role unchanged.

```sh
ROLE="$HAO/store/artifacts/amd-legacy-$FAMILY-25G342-26B131"
"$PY" -B "$GRAPHICS/tools/amd_legacy_hao_role.py" \
  --family "$FAMILY" --stock-role "$STOCK_ROLE" \
  --overlay "$WORK/$FAMILY-userspace" --out "$ROLE"
```

The corresponding first local role hashes with HAO's `# hash: without
build.json` scope are `2f5c6fe77f007903b439672f0fe9d7954c76baa2aaca902e4151b424b384967e`
for Polaris and `fdc11b7ef13ff29349e744636784bf7cd95ad2155f825c994991f5a367f561b1`
for Vega 10. A different but valid donor role or host signature may yield a
different hash; publish its manifest and explain the difference before
claiming equivalence.

## 3. Select the role in the target board's image recipe

Do this in the **separate HAO checkout used for that board**. Start from its
already reviewed `26B131` / `25G342` recipe and hardware-specific EFI. The
two small HAO files are a new locked input row and a copy of the board's
recipe with only `inputs.extensions` changed. The commands below refuse an
existing row/recipe; choose unique names when repeating a test.

```sh
ROW=tahoe_polaris_67xx_extensions_donors  # or tahoe_vega10_687f_extensions_donors
LOCK="$HAO/pipeline/inputs/golden/26B131"
BASE_RECIPE="$HAO/pipeline/assemblies/your-board-26B131.json"
NEW_RECIPE="$HAO/pipeline/assemblies/your-board-$FAMILY-26B131.json"
test ! -e "$LOCK/$ROW" && test ! -e "$NEW_RECIPE" || exit 1
printf '# Local %s candidate; Apple files stay in store.\n# hash: without build.json\n- store/artifacts/amd-legacy-%s-25G342-26B131\n' \
  "$FAMILY" "$FAMILY" > "$LOCK/$ROW"
"$PY" -I "$HAO/pipeline/lock.py" seal "$LOCK" "$ROW"
"$PY" - "$BASE_RECIPE" "$NEW_RECIPE" "$ROW" <<'PYCODE'
import json, pathlib, sys
source = pathlib.Path(sys.argv[1])
destination = pathlib.Path(sys.argv[2])
row = sys.argv[3]
recipe = json.loads(source.read_text())
if destination.exists() or recipe['golden_build'] != '26B131' or recipe['donor_build'] != '25G342' or recipe['inputs']['extensions'] != 'tahoe_extensions_donors':
    raise SystemExit('Stop: recipe is not a fresh 26B131/25G342 stock-extension copy')
recipe['inputs']['extensions'] = row
destination.write_text(json.dumps(recipe, indent=2) + '\n')
PYCODE
```

Use the board's existing HAO image-build process with `NEW_RECIPE` and its
private EFI. Inspect the built System for all five userspace bundles; inspect
the final BootKC for the three family kernel members, their dependencies and
the correct card binding. Check the image ESP against that board's EFI and
retain a bootable fallback. Do not copy the Z790 EFI to another board. A
successful HAO file build is still **not** a working display, Metal shader,
or RenderBox result.

## 4. Physical qualification and RenderBox

First establish an accelerated desktop and collect the exact active PCI ID,
driver names, Metal device name, connector and display mode. Test shader
compile plus render/compute readback and OpenGL/OpenCL/VideoToolbox as
separate results. Then run the read-only framebuffer probe on that card.
Only if its measured behavior supports destination copying should the
[Polaris](../stacks/POLARIS.md#separate-renderbox-source-candidate) or
[Vega 10](../stacks/VEGA10.md#guarded-renderbox-source) guarded RenderBox
source be built for an IconServices-only snapshot. Broader hosts require a
separate physical trial. Keep the Radeon VII and RX 6800 XT binaries out of
these candidates.
