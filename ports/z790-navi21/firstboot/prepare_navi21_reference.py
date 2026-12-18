#!/usr/bin/env python3
"""Create a private, locked Z790 GPU-boot EFI reference without -radvesa.

Copies the already verified seven-kext EFI on dogansan's Tahoe host. Only the
boot-args value in the new copy changes. The old reference and both boot EFIs
remain untouched; this command never mounts or writes an installed volume.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import runpy
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
ROW = "z790_navi21_reference_efi"
GUID = "7C436110-AB2A-4BBB-A880-FE41995C9F82"


def fail(message):
    raise SystemExit(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def command(*argv):
    return subprocess.check_output([str(x) for x in argv], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    args = parser.parse_args()
    if platform.machine() != "x86_64" or command("sw_vers", "-buildVersion") != "25G429":
        fail("Run on dogansan's Intel Tahoe 25G429 host")
    if os.geteuid() == 0:
        fail("Run as the regular Tahoe user")
    work = args.work.resolve(strict=True)
    hao = (work / "hao-patcher").resolve(strict=True)
    if command("git", "-C", hao, "rev-parse", "HEAD") != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    validator = work / "ocvalidate"
    if not validator.is_file() or not os.access(validator, os.X_OK):
        fail("Expected the previously used OpenCore 1.0.5 ocvalidate in the work folder")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    folder = hao / "pipeline/inputs/25G342"
    pin, original_path = lock["rows"](str(folder))[ROW]
    original = Path(original_path)
    if (original.is_symlink() or not original.is_dir() or
            lock["row_hash"](str(folder), ROW, str(original)) != pin or
            lock["check_row"](str(folder), ROW, str(original))):
        fail("Current private seven-kext reference differs from its HAO lock")
    gate = runpy.run_path(str(HERE / "check_cryptex_efi.py"))
    gate["check"](original)
    old_config = original / "EFI/OC/config.plist"
    config = plistlib.loads(old_config.read_bytes())
    args_text = config["NVRAM"]["Add"][GUID]["boot-args"]
    tokens = args_text.split()
    if tokens.count("-radvesa") != 1 or tokens.count("-v") != 1 or tokens.count("-crypt_force_avx") != 1:
        fail("Private reference does not have exactly one -radvesa, -v and -crypt_force_avx")
    config["NVRAM"]["Add"][GUID]["boot-args"] = " ".join(t for t in tokens if t != "-radvesa")
    output = work / "gg-navi21-private"
    if output.exists() or output.is_symlink():
        fail("Private GPU reference already exists; preserve it for review")
    rowfile = folder / ROW
    backup_row = work / "z790-reference-row-before-navi21.txt"
    if backup_row.exists():
        fail("Private reference row backup already exists; preserve it for review")
    old_row_text = rowfile.read_text()
    old_umask = os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix=".gg-navi21-private-", dir=work) as temp:
            staged = Path(temp) / "reference"
            subprocess.run(["/usr/bin/ditto", str(original), str(staged)], check=True)
            new_config = staged / "EFI/OC/config.plist"
            fmt = plistlib.FMT_BINARY if old_config.read_bytes().startswith(b"bplist") else plistlib.FMT_XML
            new_config.write_bytes(plistlib.dumps(config, fmt=fmt, sort_keys=False))
            if plistlib.loads(new_config.read_bytes())["NVRAM"]["Add"][GUID]["boot-args"] != config["NVRAM"]["Add"][GUID]["boot-args"]:
                fail("Private GPU reference boot args did not round-trip")
            private_manifest = staged / "private-manifest.json"
            if private_manifest.is_file():
                record = json.loads(private_manifest.read_text())
                if record.get("config_sha256") != sha(old_config) or record.get("files", {}).get("EFI/OC/config.plist") != sha(old_config):
                    fail("Existing private EFI manifest differs from its source config")
                record["config_sha256"] = sha(new_config)
                record["files"]["EFI/OC/config.plist"] = sha(new_config)
                private_manifest.write_text(json.dumps(record, indent=2) + "\n")
            gate["check"](staged)
            subprocess.run([str(validator), str(new_config)], check=True)
            before = {p.relative_to(original): sha(p) for p in original.rglob("*") if p.is_file()}
            after = {p.relative_to(staged): sha(p) for p in staged.rglob("*") if p.is_file()}
            permitted = {Path("EFI/OC/config.plist")}
            if private_manifest.is_file():
                permitted.add(Path("private-manifest.json"))
            if before.keys() != after.keys() or {p for p in before if before[p] != after[p]} != permitted:
                fail("Private GPU reference changed files beyond its config and manifest")
            staged.rename(output)
    finally:
        os.umask(old_umask)
    os.chmod(output, 0o700)
    new_pin = lock["row_hash"](str(folder), ROW, str(output))
    backup_row.write_text(old_row_text)
    os.chmod(backup_row, 0o600)
    rowfile.write_text(f"{new_pin} {output}\n")
    if lock["row_hash"](str(folder), ROW, str(output)) != new_pin:
        fail("New private GPU reference differs from its HAO lock")
    print(f"Private Z790 GPU reference locked: {new_pin}")
    print(f"Private config SHA-256: {sha(output / 'EFI/OC/config.plist')}")
    print("Only the new private copy loses -radvesa; no installed EFI or disk was changed.")


if __name__ == "__main__":
    main()
