#!/usr/bin/env python3
"""Package only the small text records needed to diagnose a Tahoe boot-donor hash mismatch.

No EFI, SMBIOS data, KDK, installer, binary payload or disk image is included.
The output ZIP is new and remains on the APFS scratch volume until its owner
chooses to share it.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile


FILES = {
    "donor-recipe.json": "donor-inputs-25G342-26B131/recipe.json",
    "preboot-recovery-map.tsv": "donor-inputs-25G342-26B131/preboot-recovery-map.tsv",
    "boot-manifest.json": "tahoe-boot-25G342-26B131/manifest.json",
    "boot-build.json": "tahoe-boot-25G342-26B131/build.json",
}
MAX_BYTES = 2 << 20


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    args = parser.parse_args()
    scratch = args.scratch.resolve(strict=True)
    mounts = subprocess.check_output(["mount"], text=True)
    if not any(f" on {scratch} (apfs," in line for line in mounts.splitlines()):
        parser.error("scratch is not a mounted APFS volume")
    inputs = scratch / "z790-hao-inputs"
    contents = {}
    for label, relative in FILES.items():
        source = inputs / relative
        if source.is_symlink() or not source.is_file() or source.stat().st_size > MAX_BYTES:
            parser.error(f"missing, linked or unexpectedly large diagnostic text file: {source}")
        contents[label] = source.read_bytes()
    for label in ("donor-recipe.json", "boot-manifest.json", "boot-build.json"):
        json.loads(contents[label])
    destination = inputs / "z790-tahoe-boot-diagnostics.zip"
    if destination.exists():
        parser.error(f"output already exists: {destination}")
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for label, data in contents.items():
            archive.writestr(label, data)
    print(destination)
    for label, data in contents.items():
        print(f"{label}: {len(data)} bytes SHA-256 {hashlib.sha256(data).hexdigest()}")
    print("Text records only; no EFI, credentials or Apple binaries included.")


if __name__ == "__main__":
    main()
