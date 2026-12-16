#!/usr/bin/env python3
"""Read-only byte comparison of a built EFI tree and its installed copy.

Run only after the final HAO image and boot EFI have been built and checked.
This program neither mounts a partition nor changes any file.
"""

import argparse
import hashlib
from pathlib import Path


def files(root):
    result = {}
    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if path.name.startswith("._") or path.name == ".DS_Store":
            continue  # Finder/FAT32 metadata, not EFI content
        if path.is_symlink():
            raise ValueError(f"symlink in EFI: {rel}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"non-file in EFI: {rel}")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        result[rel] = digest.hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", required=True, type=Path,
                        help="EFI directory from the final HAO boot-efi output")
    parser.add_argument("--actual", required=True, type=Path,
                        help="EFI directory on the mounted target ESP")
    args = parser.parse_args()
    expected = args.expected.resolve(strict=True)
    actual = args.actual.resolve(strict=True)
    if not expected.is_dir() or not actual.is_dir():
        parser.error("both arguments must be EFI directories")
    a, b = files(expected), files(actual)
    if not a or "OC/config.plist" not in a or "BOOT/BOOTx64.efi" not in a:
        parser.error("expected tree is not a complete OpenCore EFI")
    missing, extra = sorted(a.keys() - b.keys()), sorted(b.keys() - a.keys())
    changed = sorted(name for name in a.keys() & b.keys() if a[name] != b[name])
    if missing or extra or changed:
        print(f"EFI DIFFER: {len(missing)} missing, {len(extra)} extra, "
              f"{len(changed)} changed")
        for label, names in (("MISSING", missing), ("EXTRA", extra), ("CHANGED", changed)):
            for name in names[:30]:
                print(f"{label}: {name}")
        raise SystemExit(1)
    print(f"EFI MATCH: {len(a)} substantive files are byte-identical")


if __name__ == "__main__":
    main()
