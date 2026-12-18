#!/usr/bin/env python3
"""Stage a checked CryptexFixup EFI delta without changing a mounted EFI or image.

The source config can be the installed ADATA final-3 config or its verbose
variant. The caller must supply its observed SHA-256. Output contains only a
new config.plist, the pinned kext, and a record; it contains private SMBIOS
data if the source config did, so keep the output local.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import tarfile
import zipfile


APPLE_GUID = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
BUNDLE = "CryptexFixup.kext"
OCLP_MEMBER = "payloads/Kexts/Acidanthera/CryptexFixup-v1.0.5-RELEASE.zip"
KNOWN_CONFIG_HASHES = {
    "353e837a3ca0ba032cdb875c0deec570688a3369186634abc69aa77f8675ac62",
    "56ac8521a4954400c07f2cdf13b87819c4b46875c4b9d4ba51bb39acdee6e97a",
}
ENTRY = dict(
    Arch="x86_64", BundlePath=BUNDLE, Comment="CryptexFixup",
    Enabled=True, ExecutablePath="Contents/MacOS/CryptexFixup",
    MaxKernel="", MinKernel="20.0.0", PlistPath="Contents/Info.plist",
)


def fail(message: str) -> None:
    raise SystemExit(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_pinned_oclp(hao: Path) -> bytes:
    row = hao / "pipeline/inputs/common/oclp_source"
    lines = [line.strip() for line in row.read_text().splitlines()
             if line.strip() and not line.startswith("#")]
    if len(lines) != 1:
        fail("Expected exactly one pinned oclp_source row")
    expected, relative = lines[0].split(maxsplit=1)
    relative_path = Path(relative)
    if (not re.fullmatch(r"[0-9a-f]{64}", expected)
            or relative_path.is_absolute() or ".." in relative_path.parts
            or not relative_path.parts or relative_path.parts[0] != "store"):
        fail("Invalid oclp_source row")
    archive = (hao / relative).resolve(strict=True)
    if not archive.is_relative_to((hao / "store").resolve(strict=True)):
        fail("oclp_source path escapes HAO's store")
    data = archive.read_bytes()
    if sha256(data) != expected:
        fail("Pinned OCLP source archive hash differs")
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        member = tar.extractfile(OCLP_MEMBER)
        if member is None:
            fail("Pinned OCLP source lacks CryptexFixup 1.0.5")
        return member.read()


def kext_files(hao: Path, payload_zip: bytes) -> dict[str, bytes]:
    provenance = json.loads(
        (hao / "patches/hao-opencore/src/kext-provenance.json").read_text()
    )[BUNDLE]["files"]
    result = {}
    with zipfile.ZipFile(io.BytesIO(payload_zip)) as payload:
        for relative, expected in provenance.items():
            matches = [name for name in payload.namelist()
                       if name == f"{BUNDLE}/{relative}"
                       or name.endswith(f"/{BUNDLE}/{relative}")]
            if len(matches) != 1:
                fail(f"Expected exactly one pinned {relative}; found {len(matches)}")
            data = payload.read(matches[0])
            if sha256(data) != expected:
                fail(f"Pinned CryptexFixup hash mismatch: {relative}")
            result[relative] = data
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hao", type=Path, required=True,
                        help="patched, input-complete hao-patcher checkout")
    parser.add_argument("--config", type=Path, required=True,
                        help="current ADATA EFI/OC/config.plist, read only")
    parser.add_argument("--expect-config-sha256", required=True,
                        help="SHA-256 observed from the exact current config")
    parser.add_argument("--ocvalidate", type=Path, required=True,
                        help="OpenCore 1.0.5 ocvalidate executable")
    parser.add_argument("--output", type=Path, required=True,
                        help="fresh private output directory; never an EFI mount")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{64}", args.expect_config_sha256):
        fail("Expected config hash must be 64 lowercase SHA-256 characters")
    source = args.config.resolve(strict=True)
    if source.name != "config.plist" or source.parent.name != "OC" or source.parent.parent.name != "EFI":
        fail("Source must be EFI/OC/config.plist")
    output = args.output.resolve()
    if output.exists():
        fail(f"Refusing to overwrite {output}")
    if output.is_relative_to(source.parents[2]):
        fail("Output must be outside the source EFI volume or source tree")
    original = source.read_bytes()
    if sha256(original) != args.expect_config_sha256:
        fail("Current config hash differs from the supplied value")
    if sha256(original) not in KNOWN_CONFIG_HASHES:
        fail("Source is neither the reported final-3 config nor its verbose variant")
    config = plistlib.loads(original)
    if config["PlatformInfo"]["Generic"]["SystemProductName"] != "MacPro7,1":
        fail("Source config is not the Z790 MacPro7,1 candidate")
    nvram = config["NVRAM"]["Add"][APPLE_GUID]
    if nvram.get("csr-active-config") != bytes.fromhex("03080000"):
        fail("Source config has unexpected csr-active-config")
    if config["Misc"]["Security"]["SecureBootModel"] != "Disabled":
        fail("Source config has unexpected SecureBootModel")
    add = config["Kernel"]["Add"]
    if sum(k.get("BundlePath") == "Lilu.kext" and k.get("Enabled") for k in add) != 1:
        fail("Expected exactly one enabled Lilu.kext")
    if any(k.get("BundlePath") == BUNDLE for k in add):
        fail("CryptexFixup is already in this config; refusing a second insertion")
    if not any(k.get("BundlePath") == "HaoExec.kext" and k.get("Enabled") for k in add):
        fail("Source config lacks the image-bound HaoExec.kext; is this the final-3 EFI?")
    args_list = nvram["boot-args"].split()
    if "-radvesa" not in args_list or "-crypt_force_avx" in args_list:
        fail("Expected original -radvesa and no existing -crypt_force_avx")
    index = next(i for i, k in enumerate(add) if k.get("BundlePath") == "Lilu.kext")
    add.insert(index + 1, ENTRY.copy())
    args_list.append("-crypt_force_avx")
    nvram["boot-args"] = " ".join(args_list)
    files = kext_files(args.hao, read_pinned_oclp(args.hao))
    old_umask = os.umask(0o077)
    try:
        output.mkdir(parents=True, mode=0o700)
        config_path = output / "config.plist"
        config_path.write_bytes(plistlib.dumps(config, sort_keys=False))
        for relative, data in files.items():
            target = output / BUNDLE / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        checked = subprocess.run([str(args.ocvalidate.resolve(strict=True)), str(config_path)],
                                 capture_output=True, text=True)
        if "only compatible with OpenCore version 1.0.5!" not in checked.stdout + checked.stderr:
            fail("Expected the pinned OpenCore 1.0.5 ocvalidate")
        if checked.returncode:
            fail("ocvalidate failed:\n" + checked.stdout + checked.stderr)
        record = {
            "status": "EFI delta staged; source EFI and image unchanged",
            "source_config_sha256": sha256(original),
            "new_config_sha256": sha256(config_path.read_bytes()),
            "kext_sha256": {name: sha256(data) for name, data in files.items()},
            "boot_args": args_list,
            "ocvalidate": (checked.stdout + checked.stderr).strip(),
        }
        (output / "record.json").write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record, indent=2))
        print(f"Staged files: {output}; no EFI or image was changed.")
    finally:
        os.umask(old_umask)


if __name__ == "__main__":
    main()
