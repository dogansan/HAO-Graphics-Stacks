#!/usr/bin/env python3
"""Make an offline Z790 Golden Gate config candidate from the sanitized Tahoe reference.

This does not make a bootable HAO EFI or modify the tester's working EFI.
"""

from __future__ import annotations

import hashlib
import argparse
import json
import plistlib
import shutil
import zipfile
from pathlib import Path


KEEP_KEXTS = {
    "Lilu.kext",
    "VirtualSMC.kext",
    "WhateverGreen.kext",
    "NVMeFix.kext",
    "AppleIGC.kext",
    "USBMap.kext",
}
CRYPTEX_ZIP_SHA256 = "25041d94a0fe9a0261caf0ba89b36dfcb21682bf3c697a34bcaddc839576ab30"
CRYPTEX_FILES = {
    "Contents/Info.plist": "e386c05d7b41fefe2c9f9c6da2042ad1c95561adc1439b7f1c8a6ea0f987dc37",
    "Contents/MacOS/CryptexFixup": "7d746c6a07f3afdd53235d7a7d5bb3a1f2ed94e8dd99eeeabb0e54c04e8444f7",
}
CRYPTEX_ENTRY = dict(
    Arch="x86_64", BundlePath="CryptexFixup.kext", Comment="CryptexFixup",
    Enabled=True, ExecutablePath="Contents/MacOS/CryptexFixup",
    MaxKernel="", MinKernel="20.0.0", PlistPath="Contents/Info.plist",
)
ARPT_ACPI = "SSDT-PC00-RP01-ARPT.aml"
BE200_PATH = "PciRoot(0x0)/Pci(0x1C,0x0)/Pci(0x0,0x0)"
GPU_PATH = "PciRoot(0x0)/Pci(0x1,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)"
RE_GUID = "4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102"
APPLE_GUID = "7C436110-AB2A-4BBB-A880-FE41995C9F82"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-efi", type=Path, required=True)
    parser.add_argument("--cryptexfixup-zip", type=Path, required=True,
                        help="pinned Acidanthera CryptexFixup 1.0.5 RELEASE archive")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source_efi.resolve(strict=True)
    output = args.output.resolve() / "EFI"
    if output.parent.exists():
        raise SystemExit(f"Refusing to overwrite existing candidate: {output.parent}")
    archive = args.cryptexfixup_zip.resolve(strict=True)
    if sha256(archive) != CRYPTEX_ZIP_SHA256:
        raise SystemExit("CryptexFixup 1.0.5 archive differs from the pinned release")
    with zipfile.ZipFile(archive) as payload:
        cryptex_files = {}
        for relative, expected in CRYPTEX_FILES.items():
            data = payload.read(f"CryptexFixup.kext/{relative}")
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit(f"CryptexFixup file differs: {relative}")
            cryptex_files[relative] = data
    source_config = source / "OC" / "config.plist"
    source_hash = sha256(source_config)
    original = plistlib.loads(source_config.read_bytes())
    dummy = {
        "SystemSerialNumber": "SERIAL000000",
        "BoardSerialNumber": "SERIAL000000",
        "MLB": "00000000000000000",
        "SystemUUID": "00000000-0000-0000-0000-000000000000",
        "ROM": b"\x00" * 6,
    }
    for section, values in original["PlatformInfo"].items():
        if not isinstance(values, dict):
            continue
        for key, expected in dummy.items():
            if key in values and values[key] != expected:
                raise SystemExit(f"Source EFI has a non-placeholder PlatformInfo value: {section}/{key}")
    shutil.copytree(source, output, ignore=shutil.ignore_patterns("._*"))
    config_path = output / "OC" / "config.plist"
    config = plistlib.loads(config_path.read_bytes())

    # BIOS-disabled BE200 has no first-boot Wi-Fi role. The inherited Navi 21
    # ATY injection is not qualified for a software-framebuffer first boot.
    config["DeviceProperties"]["Add"].pop(BE200_PATH, None)
    config["DeviceProperties"]["Add"].pop(GPU_PATH, None)
    config["ACPI"]["Add"] = [
        entry for entry in config["ACPI"]["Add"] if entry["Path"] != ARPT_ACPI
    ]
    (output / "OC" / "ACPI" / ARPT_ACPI).unlink()

    config["Kernel"]["Add"] = [
        entry for entry in config["Kernel"]["Add"]
        if entry["BundlePath"] in KEEP_KEXTS
    ]
    if (len(config["Kernel"]["Add"]) != len(KEEP_KEXTS)
            or {entry["BundlePath"] for entry in config["Kernel"]["Add"]} != KEEP_KEXTS):
        raise SystemExit("The six required kext entries are not present exactly once")
    for entry in config["Kernel"]["Add"]:
        entry["Enabled"] = True
        entry["MaxKernel"] = ""
    lilu = next(i for i, entry in enumerate(config["Kernel"]["Add"])
                if entry["BundlePath"] == "Lilu.kext")
    config["Kernel"]["Add"].insert(lilu + 1, CRYPTEX_ENTRY.copy())
    config["Kernel"]["Patch"] = []  # Tahoe offsets lack 26B131 BootKC binding.

    for kext in (output / "OC" / "Kexts").iterdir():
        if kext.is_dir() and kext.name not in KEEP_KEXTS:
            shutil.rmtree(kext)
    for relative, data in cryptex_files.items():
        target = output / "OC" / "Kexts" / "CryptexFixup.kext" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    usb_map_path = output / "OC" / "Kexts" / "USBMap.kext" / "Contents" / "Info.plist"
    usb_map = plistlib.loads(usb_map_path.read_bytes())
    old_personality = usb_map["IOKitPersonalities"].pop("iMacPro1,1-XHCI")
    old_personality["model"] = "MacPro7,1"
    usb_map["IOKitPersonalities"]["MacPro7,1-XHCI"] = old_personality
    usb_map_path.write_bytes(plistlib.dumps(usb_map, sort_keys=False))

    platform = config["PlatformInfo"]
    platform["Automatic"] = True
    platform["Generic"]["SystemProductName"] = "MacPro7,1"
    for section in ("SMBIOS", "DataHub"):
        platform[section]["SystemProductName"] = "MacPro7,1"
    platform["SMBIOS"]["BoardType"] = 11
    platform["SMBIOS"]["ProcessorType"] = platform["Generic"]["ProcessorType"]

    add = config["NVRAM"]["Add"]
    delete = config["NVRAM"]["Delete"]
    for key in ("revcpu", "revcpuname", "revpatch", "rtc-blacklist"):
        add[RE_GUID].pop(key, None)
        if key in delete[RE_GUID]:
            delete[RE_GUID].remove(key)
    for key in (
        "ForceDisplayRotationInEFI", "SystemAudioVolume", "bluetoothExternalDongleFailed",
        "revpatch",
    ):
        add[APPLE_GUID].pop(key, None)
        if key in delete[APPLE_GUID]:
            delete[APPLE_GUID].remove(key)
    # The 26B131 hello path starts at Language Chooser only with this NVRAM
    # variable cleared; removing it from Add alone leaves firmware state.
    add[APPLE_GUID].pop("prev-lang:kbd", None)
    if "prev-lang:kbd" not in delete[APPLE_GUID]:
        delete[APPLE_GUID].append("prev-lang:kbd")
    if "bluetoothInternalControllerInfo" in delete[APPLE_GUID]:
        delete[APPLE_GUID].remove("bluetoothInternalControllerInfo")
    arguments = add[APPLE_GUID]["boot-args"].split()
    stale = {"-amfipassbeta", "-btlfxbeta", "-ibtcompatbeta", "revpatch=auto,sbvmm"}
    add[APPLE_GUID]["boot-args"] = " ".join(arg for arg in arguments if arg not in stale)

    config["Kernel"]["Quirks"]["AppleXcpmCfgLock"] = False
    config["Kernel"]["Quirks"]["XhciPortLimit"] = False
    add[APPLE_GUID]["csr-active-config"] = bytes.fromhex("03080000")
    add[APPLE_GUID]["boot-args"] = (
        "keepsyms=1 -lilubetaall -vsmcbeta -wegbeta -no_compat_check "
        "ipc_control_port_options=0 -radvesa -crypt_force_avx -v"
    )
    config_path.write_bytes(plistlib.dumps(config, sort_keys=False))
    files = {
        path.relative_to(output.parent).as_posix(): sha256(path)
        for path in sorted(output.rglob("*")) if path.is_file()
    }
    manifest = {
        "source_config_sha256": source_hash,
        "candidate_config_sha256": sha256(config_path),
        "files": files,
    }
    (output.parent / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"candidate={output.parent}")
    print(f"source_config_sha256={source_hash}")
    print(f"candidate_config_sha256={sha256(config_path)}")
    print(f"files={len(files)}")


if __name__ == "__main__":
    main()
