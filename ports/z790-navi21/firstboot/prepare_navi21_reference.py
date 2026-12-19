#!/usr/bin/env python3
"""Create a private, locked Z790 GPU-boot EFI reference without -radvesa.

Accepts the historical six-kext private reference or a corrected seven-kext
one. For the six-kext case, adds the locally staged, hash-checked CryptexFixup
files and the public corrected config while retaining the owner's four private
SMBIOS fields. The old reference and both boot EFIs remain untouched.
"""

import argparse
import copy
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
IDENTITIES = ("SystemSerialNumber", "MLB", "SystemUUID", "ROM")
DUMMY = {"SystemSerialNumber": "SERIAL000000", "MLB": "00000000000000000",
         "SystemUUID": "00000000-0000-0000-0000-000000000000", "ROM": bytes(6)}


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


def normalized(config):
    result = copy.deepcopy(config)
    for key in IDENTITIES:
        result["PlatformInfo"]["Generic"][key] = DUMMY[key]
    return result


def staged_cryptex(work, gate):
    trial = work / "cryptex-efi-trial-1/staged"
    record_path = trial / "record.json"
    if not record_path.is_file():
        fail("The pinned CryptexFixup trial record is absent")
    record = json.loads(record_path.read_text())
    if (record.get("status") != "EFI delta staged; source EFI and image unchanged" or
            record.get("kext_sha256") != gate["FILES"] or
            not (trial / "config.plist").is_file() or
            record.get("new_config_sha256") != sha(trial / "config.plist")):
        fail("The staged CryptexFixup trial differs from its record")
    bundle = trial / "CryptexFixup.kext"
    actual = {p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if p.is_file()}
    if bundle.is_symlink() or actual != set(gate["FILES"]) or any(p.is_symlink() for p in bundle.rglob("*")):
        fail("The staged CryptexFixup bundle has unexpected files or links")
    for relative, expected in gate["FILES"].items():
        if sha(bundle / relative) != expected:
            fail(f"The staged CryptexFixup file differs: {relative}")
    return bundle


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
        fail("Current private Z790 reference differs from its HAO lock")
    gate = runpy.run_path(str(HERE / "check_cryptex_efi.py"))
    old_config = original / "EFI/OC/config.plist"
    source_config = plistlib.loads(old_config.read_bytes())
    if any(source_config["PlatformInfo"]["Generic"].get(key) in (None, DUMMY[key])
           for key in IDENTITIES):
        fail("Private reference lacks one or more local SMBIOS identifiers")
    enabled = {row["BundlePath"] for row in source_config["Kernel"]["Add"] if row["Enabled"]}
    six = "CryptexFixup.kext" not in enabled
    if six:
        historical = plistlib.loads((HERE / "firstboot-config-final3-historical.plist").read_bytes())
        if normalized(source_config) != historical:
            fail("Six-kext private reference differs beyond its four SMBIOS identifiers")
        bundle = staged_cryptex(work, gate)
        config = plistlib.loads((HERE / "firstboot-config.plist").read_bytes())
        for key in IDENTITIES:
            config["PlatformInfo"]["Generic"][key] = source_config["PlatformInfo"]["Generic"][key]
    else:
        gate["check"](original)
        config = source_config
        bundle = None
    tokens = config["NVRAM"]["Add"][GUID]["boot-args"].split()
    if tokens.count("-radvesa") != 1 or tokens.count("-v") != 1 or tokens.count("-crypt_force_avx") != 1:
        fail("GPU reference requires one -radvesa, -v and -crypt_force_avx before editing")
    if tokens.count("agdpmod=pikera") > 1:
        fail("GPU reference has duplicate agdpmod=pikera arguments")
    config["NVRAM"]["Add"][GUID]["boot-args"] = " ".join(
        [t for t in tokens if t != "-radvesa"]
        + ([] if "agdpmod=pikera" in tokens else ["agdpmod=pikera"]))
    config["NVRAM"]["Add"][GUID].pop("prev-lang:kbd", None)
    delete = config["NVRAM"]["Delete"][GUID]
    if "prev-lang:kbd" not in delete:
        delete.append("prev-lang:kbd")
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
            added = set()
            if bundle is not None:
                target = staged / "EFI/OC/Kexts/CryptexFixup.kext"
                if target.exists() or target.is_symlink():
                    fail("Six-kext reference already contains CryptexFixup files")
                subprocess.run(["/usr/bin/ditto", str(bundle), str(target)], check=True)
                added = {Path("EFI/OC/Kexts/CryptexFixup.kext") / name for name in gate["FILES"]}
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
                for name in added:
                    record["files"][name.as_posix()] = sha(staged / name)
                private_manifest.write_text(json.dumps(record, indent=2) + "\n")
            gate["check"](staged)
            checked = subprocess.run([str(validator), str(new_config)],
                                     capture_output=True, text=True)
            if (checked.returncode or
                    "only compatible with OpenCore version 1.0.5!" not in
                    checked.stdout + checked.stderr):
                fail("OpenCore 1.0.5 ocvalidate did not pass:\n" +
                     checked.stdout + checked.stderr)
            before = {p.relative_to(original): sha(p) for p in original.rglob("*") if p.is_file()}
            after = {p.relative_to(staged): sha(p) for p in staged.rglob("*") if p.is_file()}
            permitted = {Path("EFI/OC/config.plist")}
            if private_manifest.is_file():
                permitted.add(Path("private-manifest.json"))
            if (set(after) != set(before) | added or
                    {p for p in before if before[p] != after[p]} != permitted):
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
    print("OpenCore 1.0.5 ocvalidate: PASS")
    if six:
        print("New private copy adds pinned CryptexFixup, -crypt_force_avx, -v and agdpmod=pikera; -radvesa is removed.")
    else:
        print("New private copy removes -radvesa and retains CryptexFixup, -crypt_force_avx and -v; agdpmod=pikera is added.")
    print("No installed EFI or physical disk was changed.")


if __name__ == "__main__":
    main()
