#!/usr/bin/env python3
"""Read-only structural check before a file-backed Z790 HAO image build."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    args = parser.parse_args()
    kit = args.kit.resolve(strict=True)
    data = json.loads((kit / "kit.json").read_text())
    config = data.get("config", {})
    if data.get("schema") != 1 or data.get("assembly") != "z790-navi21-26B131":
        parser.error("this is not the pinned Z790 26B131 assembly kit")
    if config.get("size_bytes") != 107374182400:
        parser.error("unexpected image size")
    if config.get("environment", {}).get("HAO_TARGET_MODEL") != "MacPro7,1":
        parser.error("unexpected OpenCore target model")
    if any(key in config for key in ("disk", "confirm_disk", "disk_identity", "image")):
        parser.error("kit already names a disk or image target")
    if "hao-opencore" not in [post.get("name") for post in config.get("posts", [])]:
        parser.error("final BootKC and EFI binding post is missing")
    for relative in ("assembly-source/golden-assemble.sh", "assembly-source/kit.py",
                     "py-x86_64/bin/python3.12", "assembly-source/esp/EFI/OC/config.plist"):
        if not (kit / relative).is_file():
            parser.error(f"kit file missing: {relative}")
    print("Z790 KIT STRUCTURE: PASS; file-backed build still needs final BootKC binding")


if __name__ == "__main__":
    main()
