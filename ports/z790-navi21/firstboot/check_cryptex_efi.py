#!/usr/bin/env python3
"""Require pinned CryptexFixup, AVX2 activation and verbose first boot in a Z790 EFI."""

import argparse
import hashlib
from pathlib import Path
import plistlib

FILES = {
    "Contents/Info.plist": "e386c05d7b41fefe2c9f9c6da2042ad1c95561adc1439b7f1c8a6ea0f987dc37",
    "Contents/MacOS/CryptexFixup": "7d746c6a07f3afdd53235d7a7d5bb3a1f2ed94e8dd99eeeabb0e54c04e8444f7",
}
APPLE_GUID = "7C436110-AB2A-4BBB-A880-FE41995C9F82"


def check(root: Path) -> None:
    """Check a folder containing EFI/OC; raise ValueError on an incomplete EFI."""
    config = plistlib.loads((root / "EFI/OC/config.plist").read_bytes())
    entries = config["Kernel"]["Add"]
    lilu = [i for i, row in enumerate(entries)
            if row.get("BundlePath") == "Lilu.kext" and row.get("Enabled")]
    cryptex = [i for i, row in enumerate(entries)
               if row.get("BundlePath") == "CryptexFixup.kext" and row.get("Enabled")]
    if len(lilu) != 1 or len(cryptex) != 1 or cryptex[0] != lilu[0] + 1:
        raise ValueError("Expected one enabled CryptexFixup immediately after Lilu")
    row = entries[cryptex[0]]
    if (row.get("Arch") != "x86_64" or row.get("ExecutablePath") != "Contents/MacOS/CryptexFixup"
            or row.get("PlistPath") != "Contents/Info.plist" or row.get("MinKernel") != "20.0.0"
            or row.get("MaxKernel") != ""):
        raise ValueError("CryptexFixup OpenCore entry differs from the pinned Z790 entry")
    args = config["NVRAM"]["Add"][APPLE_GUID]["boot-args"].split()
    if args.count("-crypt_force_avx") != 1:
        raise ValueError("Expected exactly one -crypt_force_avx boot argument")
    if args.count("-v") != 1:
        raise ValueError("Expected exactly one -v boot argument for first-boot diagnosis")
    bundle = root / "EFI/OC/Kexts/CryptexFixup.kext"
    for relative, expected in FILES.items():
        path = bundle / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Pinned CryptexFixup file missing or changed: {relative}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="directory containing EFI/OC")
    check(parser.parse_args().root)
    print("Z790 CryptexFixup EFI gate: PASS")
