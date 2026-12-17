#!/usr/bin/env python3
"""Point Z790 HAO folder rows at their real directories before golden-run.

HAO's lock.py stage uses cp -Rpc for directory rows; cp preserves a root
symlink, and stage rejects the resulting link as not being a folder. This
tool changes only local row path text, never a row hash or source artifact.
It checks every bootstrap row before writing any row file.
"""

import argparse
import os
from pathlib import Path
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
PINNED = "b3367205d7244fb4289a186cb487fea3f3a40235"
EXTRA = ("z790_navi21_reference_efi",)


def fail(message):
    raise SystemExit(message)


def row_line(path):
    lines = path.read_text().splitlines(keepends=True)
    active = [(i, line) for i, line in enumerate(lines)
              if line.strip() and not line.lstrip().startswith("#")]
    if len(active) != 1 or len(active[0][1].split()) != 2:
        fail(f"Unexpected HAO row format: {path}")
    return lines, active[0][0], active[0][1].split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hao", type=Path, default=Path.home() / "z790-hao-work/hao-patcher")
    parser.add_argument("--apply", action="store_true", help="write verified direct directory paths into local rows")
    args = parser.parse_args()
    hao = args.hao.resolve(strict=True)
    if subprocess.check_output(["git", "-C", str(hao), "rev-parse", "HEAD"], text=True).strip() != PINNED:
        fail("HAO source is not at the pinned commit")
    checker = runpy.run_path(str(HERE / "check_z790_input_rows.py"))
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    folders = [hao / "pipeline/inputs/golden/26B131", hao / "pipeline/inputs/25G342",
               hao / "pipeline/inputs/common"]
    tables = [lock["rows"](str(folder)) for folder in folders]
    names = checker["CORE"] + checker["BOOTSTRAP_SUPPORT"] + EXTRA
    absent_expected = {"kernel_repair_efi", "kernel_repair_binding", "intel_commpage_abi"}
    changes = []
    print(f"Checking {len(names)} HAO bootstrap rows and root path types...", flush=True)
    for name in names:
        found = next(((folder, table[name]) for folder, table in zip(folders, tables)
                     if name in table), None)
        if found is None:
            fail(f"No HAO row for {name}")
        folder, (expected, path) = found
        path = Path(path)
        # These three collection-specific repair rows are deliberately not
        # used by the bootstrap kit. Its launcher checks their absence.
        if name in absent_expected:
            continue
        if not path.exists():
            fail(f"Required {name} row is missing: {path}")
        if expected == "-":
            if name != "display_install_helper" or path.is_symlink() or not path.is_file():
                fail(f"Unexpected unhashed bootstrap row: {name}")
            continue
        if lock["row_hash"](str(folder), name, str(path)) != expected:
            fail(f"HAO hash mismatch for {name}: {path}")
        if lock["check_row"](str(folder), name, str(path)):
            fail(f"HAO structural check failed for {name}: {path}")
        if not path.is_symlink() or not path.is_dir():
            continue
        target = path.resolve(strict=True)
        if not target.is_dir() or target.is_symlink() or any(c.isspace() for c in str(target)):
            fail(f"Unusable resolved directory for {name}: {target}")
        if lock["row_hash"](str(folder), name, str(target)) != expected:
            fail(f"Resolved directory hash differs for {name}: {target}")
        if lock["check_row"](str(folder), name, str(target)):
            fail(f"Resolved directory structural check failed for {name}")
        lock["source_check"](str(folder), name, str(target))
        rowfile = folder / name
        lines, index, parts = row_line(rowfile)
        if parts[0] != expected or str(path) != str(lock["resolve"](parts[1])):
            fail(f"Row text changed during check: {name}")
        lines[index] = f"{expected} {target}\n"
        changes.append((name, rowfile, "".join(lines), target))
        print(f"Root directory symlink: {name}: {path} -> {target}")
    print(f"Checked {len(names)} bootstrap rows; {len(changes)} directory symlink path(s) need direct paths")
    if not args.apply:
        print("Read-only check passed; add --apply to update only the local HAO row paths")
        return
    for name, rowfile, content, target in changes:
        temporary = rowfile.with_name(rowfile.name + ".z790-stage-path.tmp")
        if temporary.exists() or temporary.is_symlink():
            fail(f"Temporary row file already exists: {temporary}")
        temporary.write_text(content)
        os.replace(temporary, rowfile)
        print(f"Updated {name} row to real directory: {target}")
    for name, rowfile, _, target in changes:
        if Path(lock["rows"](str(rowfile.parent))[name][1]) != target:
            fail(f"Post-update row path differs for {name}")
        if lock["row_hash"](str(rowfile.parent), name, str(target)) != \
                lock["rows"](str(rowfile.parent))[name][0]:
            fail(f"Post-update row hash differs for {name}")
    print("All bootstrap folder rows now have stageable real roots; no artifact, EFI, image or disk changed")


if __name__ == "__main__":
    main()
