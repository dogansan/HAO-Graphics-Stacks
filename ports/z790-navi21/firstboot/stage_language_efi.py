#!/usr/bin/env python3
"""Stage one checked Z790 EFI config edit to clear prev-lang:kbd at boot.

Reads a mounted EFI and writes only a new private staging directory. Never
mounts, edits or writes a disk itself.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import runpy
import subprocess


GUID = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
OCVALIDATE_SHA256 = "cf4e2fa53fee10f57a5bf8437b9b1f88ef0eb11f7604a44f54307ef6e8fe1d1b"


def fail(message):
    raise SystemExit(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--efi-root", required=True, type=Path,
                        help="mounted ADATA EFI root containing EFI/OC")
    parser.add_argument("--out", required=True, type=Path,
                        help="new, private staging directory")
    parser.add_argument("--expected-sha256", required=True,
                        help="SHA-256 of the mounted ADATA config before editing")
    parser.add_argument("--ocvalidate", required=True, type=Path,
                        help="pinned OpenCore 1.0.5 validator")
    args = parser.parse_args()
    if os.geteuid() == 0:
        fail("Run as the regular Tahoe user, not root")
    if args.out.exists() or args.out.is_symlink():
        fail("Staging directory already exists; preserve the previous attempt")
    source = args.efi_root / "EFI/OC/config.plist"
    if not source.is_file() or source.is_symlink():
        fail("Mounted EFI config is absent or a symlink")
    original = source.read_bytes()
    digest = sha(original)
    if digest != args.expected_sha256.lower():
        fail(f"Mounted EFI config hash differs: {digest}")
    gate = runpy.run_path(str(Path(__file__).with_name("check_cryptex_efi.py")))
    try:
        gate["check"](args.efi_root)
    except (ValueError, KeyError, FileNotFoundError) as error:
        fail(f"Current ADATA Cryptex/verbose EFI check failed: {error}")
    config = plistlib.loads(original)
    nvram = config["NVRAM"]
    tokens = nvram["Add"][GUID]["boot-args"].split()
    if tokens.count("agdpmod=pikera") != 1 or "-radvesa" in tokens:
        fail("Expected the working DisplayPort Navi 21 boot arguments")
    if "prev-lang:kbd" in nvram["Add"][GUID]:
        fail("prev-lang:kbd is in NVRAM/Add; inspect this EFI before editing")
    delete = nvram["Delete"][GUID]
    if not isinstance(delete, list) or delete.count("prev-lang:kbd") > 0:
        fail("prev-lang:kbd is already cleared or Delete has an unexpected form")
    delete.append("prev-lang:kbd")
    fmt = plistlib.FMT_BINARY if original.startswith(b"bplist") else plistlib.FMT_XML
    updated = plistlib.dumps(config, fmt=fmt, sort_keys=False)
    parsed = plistlib.loads(updated)
    if (parsed["NVRAM"]["Delete"][GUID].count("prev-lang:kbd") != 1 or
            parsed["NVRAM"]["Add"][GUID]["boot-args"] != nvram["Add"][GUID]["boot-args"]):
        fail("Staged config did not round-trip")
    validator = args.ocvalidate.resolve(strict=True)
    if not validator.is_file() or not os.access(validator, os.X_OK):
        fail("OpenCore validator is absent or not executable")
    if sha(validator.read_bytes()) != OCVALIDATE_SHA256:
        fail("Expected the pinned OpenCore 1.0.5 ocvalidate binary")
    old_mask = os.umask(0o077)
    try:
        args.out.mkdir(parents=True, mode=0o700)
        candidate = args.out / "config.plist"
        candidate.write_bytes(updated)
        checked = subprocess.run([str(validator), str(candidate)],
                                 capture_output=True, text=True)
        if checked.returncode:
            fail("ocvalidate failed: " + checked.stdout + checked.stderr)
        record = {
            "status": "language-choice EFI config staged; installed EFI unchanged",
            "source_sha256": digest,
            "staged_sha256": sha(updated),
            "change": "NVRAM/Delete/" + GUID + "/prev-lang:kbd added",
            "ocvalidate": (checked.stdout + checked.stderr).strip(),
        }
        (args.out / "record.json").write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record, indent=2))
    finally:
        os.umask(old_mask)


if __name__ == "__main__":
    main()
