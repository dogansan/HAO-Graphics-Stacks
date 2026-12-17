#!/usr/bin/env python3.14
"""Check two Z790 HAO row mismatches and correct only proven metadata drift.

The runtime ledger is the exact HAO lock.py hash input measured from the
source-built, physically booted X299 26B131 runtime, excluding its post-boot
AOT directory. It contains paths, modes and SHA-256 values, no Apple bytes.
Only file/directory permissions may be changed in the runtime. In the native
Tahoe donor row, only a root .DS_Store may be moved out after proving that
its exclusion alone yields the pinned row hash. Nothing targets an EFI,
image, snapshot or physical disk.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import runpy
import stat
import subprocess
import sys


HERE = Path(__file__).resolve().parent
HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
RUNTIME_SHA = "7ebd3912bf1ab7be68dd0277ddfceb21f794986425e71a65e14264085e1ef7df"
NATIVE_SHA = "b29646a7bd3ece9ae72213911848a7012f5eae72fa7e05b1c3454c74619b547b"
RUNTIME_REL = Path("store/artifacts/hao-runtime-26B131-20261119-5a7d3fc-stock/payload")
NATIVE_REL = Path("store/artifacts/minimal-native-25G342-26B131-corewifi-awdl-r15")
LEDGER = HERE / "runtime-row-lines.txt"
LINE = re.compile(r"(.+) ([0-7]{4}) (dir|link .+|file [0-9a-f]{64})\Z")
EXCLUDE = "root/usr/lib/hao/aot"


def fail(message: str) -> None:
    raise RuntimeError(message)


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def scan(root: Path) -> dict[str, tuple[int, str]]:
    found = {}
    for folder, dirs, files in os.walk(root):
        dirs.sort()
        for name in sorted(files + dirs):
            path = Path(folder) / name
            rel = path.relative_to(root).as_posix()
            if rel == EXCLUDE or rel.startswith(EXCLUDE + "/"):
                continue
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                body = "link " + os.readlink(path)
            elif stat.S_ISDIR(info.st_mode):
                body = "dir"
            elif stat.S_ISREG(info.st_mode):
                body = "file " + file_hash(path)
            else:
                fail(f"Unexpected special entry in runtime: {rel}")
            found[rel] = (stat.S_IMODE(info.st_mode), body)
    return found


def expected_runtime() -> dict[str, tuple[int, str]]:
    raw = LEDGER.read_bytes()
    if hashlib.sha256(raw).hexdigest() != RUNTIME_SHA:
        fail("The published runtime row ledger fails its own X299 hash")
    expected = {}
    for line in raw.decode().splitlines():
        match = LINE.fullmatch(line)
        if not match or match[1] in expected:
            fail("Invalid or duplicated runtime row ledger entry")
        expected[match[1]] = (int(match[2], 8), match[3])
    if len(expected) != 2923:
        fail("Unexpected runtime row ledger entry count")
    return expected


def runtime(hao: Path, lock: dict, repair: bool) -> bool:
    folder = hao / "pipeline/inputs/golden/26B131"
    pinned, destination = lock["rows"](str(folder))["hao_runtime"]
    destination = Path(destination)
    if pinned != RUNTIME_SHA or destination != hao / RUNTIME_REL or destination.is_symlink():
        fail("Unexpected runtime row pin or destination")
    if not destination.is_dir():
        print("Runtime row is absent; nothing to reconcile")
        return False
    expected = expected_runtime()
    actual = scan(destination)
    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    content = sorted(path for path in expected.keys() & actual.keys()
                     if actual[path][1] != expected[path][1])
    modes = sorted(path for path in expected.keys() & actual.keys()
                   if actual[path][0] != expected[path][0])
    print(f"Runtime entries: {len(actual)}; missing {len(missing)}, extra {len(extra)}, "
          f"content/link mismatches {len(content)}, mode mismatches {len(modes)}")
    for label, paths in (("missing", missing), ("extra", extra),
                         ("content/link", content), ("mode", modes)):
        for path in paths[:30]:
            detail = (f" {actual[path][0]:04o} -> {expected[path][0]:04o}"
                      if label == "mode" else "")
            print(f"  {label}: {path}{detail}")
    if missing or extra or content:
        print("Runtime contents differ; no runtime metadata changed")
        return False
    if not modes:
        good = lock["row_hash"](str(folder), "hao_runtime", str(destination)) == RUNTIME_SHA
        print("Runtime row:", "MATCH" if good else "MISMATCH despite identical ledger")
        return good
    if not repair:
        print("Runtime differs only in modes; use --repair after reviewing this output")
        return False
    if any((destination / path).lstat().st_uid != os.geteuid() for path in modes):
        print("Runtime mode change requires another owner; no runtime metadata changed")
        return False
    changed = []
    try:
        for path in sorted(modes, key=lambda p: p.count("/"), reverse=True):
            target = destination / path
            old = actual[path][0]
            if target.is_symlink():
                fail("Refusing to chmod a runtime symlink")
            os.chmod(target, expected[path][0])
            changed.append((target, old))
        good = lock["row_hash"](str(folder), "hao_runtime", str(destination)) == RUNTIME_SHA
        if not good or lock["check_row"](str(folder), "hao_runtime", str(destination)):
            fail("Runtime row still fails after mode correction")
    except Exception:
        for target, old in reversed(changed):
            os.chmod(target, old)
        raise
    print(f"Runtime row: MATCH {RUNTIME_SHA} after correcting {len(changed)} modes")
    return True


def native(hao: Path, scratch: Path, lock: dict, repair: bool) -> bool:
    folder = hao / "pipeline/inputs/golden/26B131"
    pinned, destination = lock["rows"](str(folder))["tahoe_native_donors"]
    destination = Path(destination)
    if pinned != NATIVE_SHA or destination != hao / NATIVE_REL:
        fail("Unexpected native donor row pin or destination")
    expected_source = scratch / "z790-hao-inputs/tahoe-native-25G342-26B131"
    if not destination.is_symlink() or destination.resolve() != expected_source:
        fail("Native donor row does not link to the expected APFS scratch product")
    current = lock["row_hash"](str(folder), "tahoe_native_donors", str(destination))
    if current == NATIVE_SHA:
        print("Native donor row: MATCH", current)
        return True
    metadata = expected_source / ".DS_Store"
    exclusions = lock["without"](str(folder), "tahoe_native_donors")
    hypothetical = lock["content_sha256"](str(destination),
                                           without=exclusions + (".DS_Store",))
    print("Native donor row:", current, "expected", NATIVE_SHA)
    print("Native donor hash without root .DS_Store:", hypothetical)
    if (hypothetical != NATIVE_SHA or not metadata.is_file() or metadata.is_symlink()
            or metadata.lstat().st_uid != os.geteuid()):
        print("Native donor mismatch is not proven to be only root .DS_Store; nothing moved")
        return False
    if not repair:
        print("Root .DS_Store alone explains this mismatch; use --repair to move it to quarantine")
        return False
    quarantine = scratch / "z790-hao-inputs/.hash-quarantine"
    quarantine.mkdir(mode=0o700, exist_ok=True)
    if quarantine.is_symlink() or quarantine.stat().st_uid != os.geteuid():
        fail("Unexpected native donor quarantine directory")
    saved = quarantine / ("native-root-DS_Store-" + file_hash(metadata)[:16])
    if saved.exists():
        fail(f"Quarantine destination already exists: {saved}")
    metadata.rename(saved)
    if lock["row_hash"](str(folder), "tahoe_native_donors", str(destination)) != NATIVE_SHA:
        if not metadata.exists():
            saved.rename(metadata)
        fail("Native donor still differs; .DS_Store restored")
    print(f"Native donor row: MATCH {NATIVE_SHA}; Finder metadata retained at {saved}")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    parser.add_argument("--repair", action="store_true",
                        help="correct only proven runtime modes and native .DS_Store drift")
    args = parser.parse_args()
    work = args.work.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    hao = work / "hao-patcher"
    if platform.machine() != "x86_64" or subprocess.check_output(
            ["sw_vers", "-buildVersion"], text=True).strip() != "25G429":
        fail("Run this on the reported Intel Tahoe 25G429 host")
    if subprocess.check_output(["git", "-C", str(hao), "rev-parse", "HEAD"],
                               text=True).strip() != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    if not any(f" on {scratch} (apfs," in line for line in subprocess.check_output(
            ["mount"], text=True).splitlines()):
        fail("The scratch path is not a mounted APFS volume")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    results = []
    for label, check in (("runtime", lambda: runtime(hao, lock, args.repair)),
                         ("native", lambda: native(hao, scratch, lock, args.repair))):
        try:
            results.append(check())
        except (OSError, RuntimeError) as error:
            print(f"{label}: {error}", file=sys.stderr)
            results.append(False)
    print("Reconciliation:", "both rows verified" if all(results) else "review the differences above")
    raise SystemExit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
