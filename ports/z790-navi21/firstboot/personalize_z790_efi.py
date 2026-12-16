#!/usr/bin/env python3
"""Copy only the owner's private SMBIOS identifiers into the checked Z790 EFI.

Run locally on the contributor's Mac. Never send the resulting EFI, config or
manifest to another person. This does not edit the live Tahoe boot EFI.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import uuid


KEYS = ("SystemSerialNumber", "MLB", "SystemUUID", "ROM")
DUMMY = {"SystemSerialNumber": "SERIAL000000", "MLB": "00000000000000000",
         "SystemUUID": "00000000-0000-0000-0000-000000000000", "ROM": b"\x00" * 6}


def sha256(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sanitized", type=Path, required=True,
                        help="directory containing the checked candidate EFI")
    parser.add_argument("--private-efi", type=Path, required=True,
                        help="your working private Tahoe EFI; used only to read four identifiers")
    parser.add_argument("--output", type=Path, required=True,
                        help="new, private output directory; must not exist")
    args = parser.parse_args()
    clean = args.sanitized.resolve(strict=True) / "EFI"
    private = args.private_efi.resolve(strict=True)
    target = args.output.resolve()
    if target.exists() or target == clean.parent or clean.is_relative_to(target):
        parser.error("output must be a new, separate directory")
    clean_cfg = plistlib.loads((clean / "OC/config.plist").read_bytes())
    live_cfg = plistlib.loads((private / "OC/config.plist").read_bytes())
    if clean_cfg["PlatformInfo"]["Automatic"] is not True:
        parser.error("sanitized candidate does not use automatic PlatformInfo")
    clean_ids = clean_cfg["PlatformInfo"]["Generic"]
    live_ids = live_cfg["PlatformInfo"]["Generic"]
    if any(clean_ids.get(key) != DUMMY[key] for key in KEYS):
        parser.error("candidate lacks the expected dummy Generic identifiers")
    if live_cfg["PlatformInfo"]["Generic"].get("SystemProductName") != "MacPro7,1":
        parser.error("private identity is not MacPro7,1")
    if not all(key in live_ids and live_ids[key] != DUMMY[key] for key in KEYS):
        parser.error("private EFI lacks one or more real identifiers")
    if not isinstance(live_ids["ROM"], bytes) or len(live_ids["ROM"]) != 6:
        parser.error("private ROM must be six bytes")
    try:
        uuid.UUID(live_ids["SystemUUID"])
    except (ValueError, TypeError) as error:
        parser.error(f"private SystemUUID is invalid: {type(error).__name__}")
    if not isinstance(live_ids["MLB"], str) or len(live_ids["MLB"]) != 17:
        parser.error("private MLB must be 17 characters")
    if not isinstance(live_ids["SystemSerialNumber"], str) or not live_ids["SystemSerialNumber"]:
        parser.error("private SystemSerialNumber is missing")

    old_umask = os.umask(0o077)
    try:
        shutil.copytree(clean, target / "EFI")
        output_cfg = target / "EFI/OC/config.plist"
        private_config = plistlib.loads(output_cfg.read_bytes())
        for key in KEYS:
            private_config["PlatformInfo"]["Generic"][key] = live_ids[key]
        output_cfg.write_bytes(plistlib.dumps(private_config, sort_keys=False))
        normalized = plistlib.loads(output_cfg.read_bytes())
        for key in KEYS:
            normalized["PlatformInfo"]["Generic"][key] = DUMMY[key]
        if normalized != clean_cfg:
            raise RuntimeError("private candidate differs beyond the four identifiers")
        files = {path.relative_to(target).as_posix(): sha256(path)
                 for path in sorted((target / "EFI").rglob("*")) if path.is_file()}
        manifest = {"config_sha256": sha256(output_cfg), "files": files,
                    "privacy": "contains hashes of private EFI; keep local"}
        (target / "private-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    finally:
        os.umask(old_umask)
    print(f"Private first-boot reference ready: {target}")
    print(f"Files: {len(files)}; config SHA-256: {manifest['config_sha256']}")
    print("Do not send this EFI or its manifest; only the audit result and a redacted log.")


if __name__ == "__main__":
    main()
