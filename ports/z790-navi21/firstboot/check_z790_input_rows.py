#!/usr/bin/env python3
"""Read-only inventory of core HAO 26B131 / 25G342 Z790 input rows.

This is a preflight inventory, not an image-build or boot qualification.
It never changes input rows, files, EFI, APFS volumes, or disks.
"""

import argparse
from pathlib import Path
import runpy


CORE = (
    # Golden Gate, Intel builder, and OpenCore inputs.
    "darwin27_kernel", "golden_gate_userspace",
    "tahoe_basesystem", "tahoe_kmutil", "tahoe_kc_builder",
    "opencore_release", "oclp_source",
    "python_x86_64", "python_arm64", "python_site",
    # Five Tahoe donor roles used by the assembly itself.
    "tahoe_native_donors", "tahoe_extensions_donors",
    "tahoe_boot_donors", "tahoe_driverkit_donors", "tahoe_recovery_donors",
    # HAO userspace helpers and the image-specific kernel repair chain.
    "display_state_shim", "corewifi_compat", "display_install_helper",
    "codeid_carrier", "hao_runtime", "windowserver_filter_shim",
    "corespotlight_compat_shim", "kernel_repair_efi",
    "kernel_repair_binding", "intel_commpage_abi",
)

# golden-run's golden-first inputs.sh also stages these rows. They are
# deliberately separate from the 25-row core inventory so its historical
# counts remain comparable, but a bootstrap needs all three.
BOOTSTRAP_SUPPORT = ("kdk", "fl", "psp_2.0.5")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hao", required=True, type=Path,
                        help="HAO source checkout with the Z790 port applied")
    parser.add_argument("--hash", action="store_true",
                        help="also rehash existing rows (may read many gigabytes)")
    parser.add_argument("--bootstrap-support", action="store_true",
                        help="also check golden-run's KDK, firmlink tool and PatcherSupportPkg rows")
    args = parser.parse_args()
    root = args.hao.resolve(strict=True)
    lock_script = root / "pipeline/lock.py"
    if not lock_script.is_file():
        parser.error("--hao does not contain pipeline/lock.py")
    lock = runpy.run_path(str(lock_script))
    folders = [root / "pipeline/inputs/golden/26B131",
               root / "pipeline/inputs/25G342", root / "pipeline/inputs/common"]
    tables = [lock["rows"](str(folder)) for folder in folders]
    missing = mismatch = borrowed = 0
    support_missing = support_mismatch = 0
    names = CORE + (BOOTSTRAP_SUPPORT if args.bootstrap_support else ())
    for name in names:
        found = next(((folder, table[name]) for folder, table in zip(folders, tables)
                      if name in table), None)
        if found is None:
            print(f"NO-ROW      {name}")
            if name in CORE: missing += 1
            else: support_missing += 1
            continue
        folder, (expected, path) = found
        path = Path(path)
        if not path.exists():
            print(f"MISSING     {name}: {path}")
            if name in CORE: missing += 1
            else: support_missing += 1
            continue
        if path.is_symlink() and path.is_dir():
            print(f"STAGE-ROOT-LINK {name}: {path} (HAO cp -Rpc would copy the link, not a folder)")
            if name in CORE: mismatch += 1
            else: support_mismatch += 1
            continue
        if args.hash:
            actual = lock["row_hash"](str(folder), name, str(path))
            if expected != "-" and actual != expected:
                print(f"HASH-MISMATCH {name}: {actual} != {expected} at {path}")
                if name in CORE: mismatch += 1
                else: support_mismatch += 1
                continue
            problems = lock["check_row"](str(folder), name, str(path))
            if problems:
                print(f"CHECK-FAILED {name}: {'; '.join(problems)}")
                if name in CORE: mismatch += 1
                else: support_mismatch += 1
                continue
        if "x299" in str(path).lower() and name in {
                "kernel_repair_efi", "kernel_repair_binding", "intel_commpage_abi"}:
            print(f"X299-BOUND  {name}: {path}")
            borrowed += 1
        else:
            print(f"PRESENT     {name}: {path}")
    print(f"Core inventory: {missing} missing, {mismatch} mismatch, "
          f"{borrowed} X299-bound repair inputs")
    if args.bootstrap_support:
        print(f"Bootstrap support (kdk, fl, psp_2.0.5): {support_missing} missing, "
              f"{support_mismatch} mismatch")
    print("This inventory cannot certify a Z790 image or boot. The final BootKC "
          "and all OpenCore repairs must be bound and checked together.")
    raise SystemExit(1 if missing or mismatch or borrowed or support_missing or support_mismatch else 0)


if __name__ == "__main__":
    main()
