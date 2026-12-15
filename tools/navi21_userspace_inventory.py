#!/usr/bin/env python3
"""Compare a local HAO extensions donor with a Tahoe x86_64h cache map."""

import argparse
import hashlib
import json
from pathlib import Path


EXT = "System/Library/Extensions/"
IMAGES = (
    "AMDRadeonX6000MTLDriver.bundle/Contents/MacOS/AMDRadeonX6000MTLDriver",
    "AMDRadeonX6000Shared.bundle/Contents/MacOS/AMDRadeonX6000Shared",
    "AMDShared.bundle/Contents/MacOS/AMDShared",
    "AMDShared.bundle/Contents/PlugIns/libAMDIL902.dylib",
    "AMDShared.bundle/Contents/PlugIns/libGCNASM.dylib",
    "AMDShared.bundle/Contents/PlugIns/libSC.dylib",
    "AMDRadeonX6000GLDriver.bundle/Contents/MacOS/ATIRadeonX6000SCLib.dylib",
    "AMDRadeonX6000GLDriver.bundle/Contents/MacOS/AMDRadeonX6000GLDriver",
    "AMDRadeonVADriver2.bundle/Contents/MacOS/AMDRadeonVADriver2",
)


def inventory(root: Path, cache_map: Path) -> dict:
    if not root.is_dir():
        raise ValueError("extensions root does not exist")
    mapped = {line.strip() for line in cache_map.read_text().splitlines() if line.startswith("/")}
    images = {}
    for relative in IMAGES:
        path = root / relative
        entry = {
            "on_disk": path.is_file(),
            "in_x86_64h_cache_map": "/" + EXT + relative in mapped,
        }
        if path.is_file():
            entry["on_disk_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        images[relative] = entry
    return {
        "status": "read-only-userspace-location-inventory",
        "scope": "presence only; no extraction, HAO integration or runtime claim",
        "images": images,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extensions-root", required=True, type=Path,
                        help="root ending in System/Library/Extensions")
    parser.add_argument("--cache-map", required=True, type=Path,
                        help="dyld_shared_cache_x86_64h.map from the same Tahoe build")
    args = parser.parse_args()
    try:
        result = inventory(args.extensions_root, args.cache_map)
    except (OSError, ValueError) as error:
        parser.exit(1, f"FAIL: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
