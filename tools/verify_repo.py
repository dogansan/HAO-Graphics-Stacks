#!/usr/bin/env python3
"""Offline structural and checksum validation for HAO graphics PRs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import plistlib
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DRIVERS = ROOT / "drivers"
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
STATUSES = {"candidate", "community-tested", "maintainer-tested"}
Z790_REFERENCE = ROOT / "ports" / "z790-navi21" / "reference"
Z790_FIRSTBOOT = ROOT / "ports" / "z790-navi21" / "firstboot"


def fail(message: str) -> None:
    raise ValueError(message)


def check_upstreams() -> None:
    data = json.loads((ROOT / "upstreams.json").read_text())
    if data.get("format") != 1 or not isinstance(data.get("sources"), dict):
        fail("upstreams.json: invalid format")
    for name, source in data["sources"].items():
        if not HEX40.fullmatch(source.get("commit", "")):
            fail(f"{name}: expected exact 40-character upstream commit")
        if not source.get("url", "").startswith("https://github.com/"):
            fail(f"{name}: expected GitHub source URL")
        if not source.get("license") or not source.get("role"):
            fail(f"{name}: licence and role required")


def check_driver(directory: Path) -> None:
    for filename in ("README.md", "LICENSE", "NOTICE.md", "build.sh", "manifest.json"):
        if not (directory / filename).is_file():
            fail(f"{directory.name}: missing {filename}")
    if not (directory / "src").is_dir() or not any((directory / "src").iterdir()):
        fail(f"{directory.name}: missing source")
    data = json.loads((directory / "manifest.json").read_text())
    if data.get("format") != 1 or data.get("status") not in STATUSES:
        fail(f"{directory.name}: invalid manifest format or status")
    if not data.get("name") or not data.get("target_macOS_build"):
        fail(f"{directory.name}: name and target build required")
    if not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{4}", data.get("gpu_pci_id", "")):
        fail(f"{directory.name}: exact vendor:device PCI ID required")
    files = data.get("files")
    if not isinstance(files, dict):
        fail(f"{directory.name}: files must be a mapping")
    source_files = data.get("source_files", {})
    if not isinstance(source_files, dict):
        fail(f"{directory.name}: source_files must be a mapping")
    for label, mapping in (("binary", files), ("source", source_files)):
        for relative, expected in mapping.items():
            path = directory / relative
            if Path(relative).is_absolute() or ".." in Path(relative).parts or path.is_symlink():
                fail(f"{directory.name}: unsafe {label} path {relative}")
            if not path.is_file() or not isinstance(expected, str) or not HEX64.fullmatch(expected):
                fail(f"{directory.name}: missing file or invalid SHA-256: {relative}")
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                fail(f"{directory.name}: checksum mismatch: {relative}")
    if source_files:
        actual_sources = {
            path.relative_to(directory).as_posix()
            for path in (directory / "src").rglob("*") if path.is_file()
        }
        if actual_sources != set(source_files):
            fail(f"{directory.name}: source_files does not list every source")
    binary_dir = directory / "bin"
    if binary_dir.exists():
        for path in binary_dir.rglob("*"):
            if path.is_file() and path.relative_to(directory).as_posix() not in files:
                fail(f"{directory.name}: unlisted binary: {path.name}")
    if data.get("apple_driver_included") is not False:
        fail(f"{directory.name}: Apple-derived binaries cannot be included")


def check_z790_reference() -> None:
    manifest_path = Z790_REFERENCE / "manifest.json"
    if not manifest_path.exists():
        return
    manifest = json.loads(manifest_path.read_text())
    files = manifest.get("files")
    if manifest.get("schema") != 1 or not isinstance(files, dict):
        fail("Z790 reference: invalid manifest")
    actual = {
        path.relative_to(Z790_REFERENCE).as_posix()
        for path in Z790_REFERENCE.rglob("*") if path.is_file() and path != manifest_path
    }
    if actual != set(files):
        fail("Z790 reference: manifest does not list every file")
    for relative, expected in files.items():
        path = Z790_REFERENCE / relative
        if (Path(relative).is_absolute() or ".." in Path(relative).parts
                or path.is_symlink() or not HEX64.fullmatch(expected)
                or hashlib.sha256(path.read_bytes()).hexdigest() != expected):
            fail(f"Z790 reference: invalid file or checksum: {relative}")
    config = plistlib.loads((Z790_REFERENCE / "EFI/OC/config.plist").read_bytes())
    for section in ("Generic", "DataHub", "PlatformNVRAM", "SMBIOS"):
        for key, value in config["PlatformInfo"][section].items():
            if "SerialNumber" in key and value != "SERIAL000000":
                fail(f"Z790 reference: unsanitized {section}/{key}")
            if key == "MLB" and value != "00000000000000000":
                fail(f"Z790 reference: unsanitized {section}/MLB")
            if key == "SystemUUID" and value != "00000000-0000-0000-0000-000000000000":
                fail(f"Z790 reference: unsanitized {section}/SystemUUID")
            if key == "ROM" and value != bytes(6):
                fail(f"Z790 reference: unsanitized {section}/ROM")
    apple_nvram = config["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]
    if "bluetoothInternalControllerInfo" in apple_nvram:
        fail("Z790 reference: Bluetooth controller identity remains")


def check_z790_firstboot() -> None:
    manifest_path = Z790_FIRSTBOOT / "manifest.json"
    if not manifest_path.is_file():
        fail("Z790 firstboot: missing manifest")
    manifest = json.loads(manifest_path.read_text())
    files = manifest.get("files")
    if manifest.get("schema") != 1 or not isinstance(files, dict):
        fail("Z790 firstboot: invalid manifest")
    actual = {
        path.relative_to(Z790_FIRSTBOOT).as_posix()
        for path in Z790_FIRSTBOOT.rglob("*") if path.is_file() and path != manifest_path
    }
    if actual != set(files):
        fail("Z790 firstboot: manifest does not list every file")
    for relative, expected in files.items():
        path = Z790_FIRSTBOOT / relative
        if (Path(relative).is_absolute() or ".." in Path(relative).parts
                or path.is_symlink() or not path.is_file()
                or not isinstance(expected, str) or not HEX64.fullmatch(expected)
                or hashlib.sha256(path.read_bytes()).hexdigest() != expected):
            fail(f"Z790 firstboot: invalid file or checksum: {relative}")
    config = plistlib.loads((Z790_FIRSTBOOT / "firstboot-config.plist").read_bytes())
    for section in ("Generic", "DataHub", "PlatformNVRAM", "SMBIOS"):
        for key, value in config["PlatformInfo"][section].items():
            if "SerialNumber" in key and value != "SERIAL000000":
                fail(f"Z790 firstboot: unsanitized {section}/{key}")
            if key == "MLB" and value != "00000000000000000":
                fail(f"Z790 firstboot: unsanitized {section}/MLB")
            if key == "SystemUUID" and value != "00000000-0000-0000-0000-000000000000":
                fail(f"Z790 firstboot: unsanitized {section}/SystemUUID")
            if key == "ROM" and value != bytes(6):
                fail(f"Z790 firstboot: unsanitized {section}/ROM")
    if config["PlatformInfo"]["Generic"]["SystemProductName"] != "MacPro7,1":
        fail("Z790 firstboot: wrong model")
    enabled = {entry["BundlePath"] for entry in config["Kernel"]["Add"] if entry["Enabled"]}
    expected_kexts = {"Lilu.kext", "VirtualSMC.kext", "WhateverGreen.kext",
                      "NVMeFix.kext", "AppleIGC.kext", "USBMap.kext", "CryptexFixup.kext"}
    if enabled != expected_kexts or config["Kernel"]["Patch"]:
        fail("Z790 firstboot: unexpected kexts or kernel patches")
    apple_nvram = config["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]
    if ("bluetoothInternalControllerInfo" in apple_nvram
            or not {"-radvesa", "-crypt_force_avx", "-v"}.issubset(apple_nvram["boot-args"].split())):
        fail("Z790 firstboot: Bluetooth identity or boot arguments changed")
    if ("prev-lang:kbd" in apple_nvram or
            "prev-lang:kbd" not in config["NVRAM"]["Delete"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]):
        fail("Z790 firstboot: Language Chooser NVRAM policy changed")
    legacy = Z790_FIRSTBOOT / "firstboot-config-final3-historical.plist"
    if hashlib.sha256(legacy.read_bytes()).hexdigest() != "0643beed4705fbf7d262ba36d215eabc44668ff88503c086e334e5502c60e669":
        fail("Z790 firstboot: historical final-3 config changed")
    audit = json.loads((Z790_FIRSTBOOT / "z790-target-audit.json").read_text())
    if len(audit.get("opencore_reasons", {})) != 33 or set(audit.get("kext_provenance", {})) != expected_kexts:
        fail("Z790 firstboot: audit reasons or kext inventory changed")
    patch = (Z790_FIRSTBOOT.parent / "hao-source-26b131.patch").read_text()
    marker = "diff --git a/pipeline/targets/z790_navi21.json b/pipeline/targets/z790_navi21.json\n"
    if patch.count(marker) != 1:
        fail("Z790 firstboot: public HAO patch has no unique target definition")
    target_hunk = patch.split(marker, 1)[1].split("\ndiff --git ", 1)[0]
    target_lines = [line[1:] for line in target_hunk.splitlines()
                    if line.startswith("+") and not line.startswith("+++")]
    target = json.loads("\n".join(target_lines))
    if target.get("model") != "MacPro7,1" or target.get("platform_data") != audit:
        fail("Z790 firstboot: public HAO target lacks the published reasons or kext provenance")
    for bundle in audit["kext_provenance"].values():
        if not isinstance(bundle.get("files"), dict) or not bundle["files"]:
            fail("Z790 firstboot: empty kext inventory")
        if any(not isinstance(value, str) or not HEX64.fullmatch(value) for value in bundle["files"].values()):
            fail("Z790 firstboot: invalid kext file hash")


def main() -> int:
    try:
        check_upstreams()
        directories = sorted(path for path in DRIVERS.iterdir() if path.is_dir())
        for directory in directories:
            check_driver(directory)
        check_z790_reference()
        check_z790_firstboot()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: {len(directories)} HAO driver package(s), upstream pins, Z790 reference, firstboot and checksums")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
