#!/usr/bin/env python3
"""Read-only Navi 21 donor preflight for an owner-supplied Tahoe KDK.

This checks the kernel side only. A passing result is not a boot or display test.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import re
import subprocess
import sys


REQUIRED = {
    "AMDRadeonX6000.kext": "AMDNavi21GraphicsAccelerator",
    "AMDRadeonX6000Framebuffer.kext": "AMDRadeonNavi21Controller",
    "AMDRadeonX6000HWServices.kext": "AMD Radeon X6000 HW Services",
}
SUPPORT = (
    "AMDSupport.kext",
    "AMDRadeonX6000HWServices.kext/Contents/PlugIns/AMDRadeonX6000HWLibs.kext",
    "AppleGraphicsControl.kext/Contents/PlugIns/AppleGraphicsDeviceControl.kext",
    "AppleGraphicsControl.kext/Contents/PlugIns/AppleGraphicsDevicePolicy.kext",
    "AppleGraphicsPowerManagement.kext",
)


def extensions_root(kdk: Path) -> Path:
    candidates = (kdk, kdk / "System/Library/Extensions")
    for candidate in candidates:
        if (candidate / "AMDRadeonX6000.kext/Contents/Info.plist").is_file():
            return candidate
    raise ValueError("expected a KDK directory or its System/Library/Extensions directory")


def inspect_bundle(root: Path, relative: str, pci: str | None) -> dict:
    bundle = root / relative
    info_path = bundle / "Contents/Info.plist"
    if not info_path.is_file():
        raise ValueError(f"missing {relative}/Contents/Info.plist")
    info = plistlib.loads(info_path.read_bytes())
    executable_name = info.get("CFBundleExecutable")
    if not isinstance(executable_name, str):
        raise ValueError(f"missing CFBundleExecutable in {relative}")
    executable = bundle / "Contents/MacOS" / executable_name
    if not executable.is_file():
        raise ValueError(f"missing executable in {relative}")
    archs = subprocess.run(
        ["/usr/bin/lipo", "-archs", str(executable)],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    if "x86_64" not in archs:
        raise ValueError(f"no x86_64 slice in {relative}")
    result = {
        "bundle_id": info.get("CFBundleIdentifier"),
        "version": info.get("CFBundleVersion"),
        "architectures": archs,
        "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
    }
    if pci is not None:
        personality = REQUIRED[relative]
        settings = info.get("IOKitPersonalities", {}).get(personality)
        if not isinstance(settings, dict):
            raise ValueError(f"missing {personality} in {relative}")
        match = settings.get("IOPCIMatch", "")
        if not isinstance(match, str) or pci not in match.lower().split():
            raise ValueError(f"{relative}/{personality} does not match {pci}")
        result["personality"] = personality
        result["pci_match"] = pci
    return result


def inspect(kdk: Path, device_id: str) -> dict:
    if not re.fullmatch(r"[0-9a-f]{4}", device_id):
        raise ValueError("device ID must be four lowercase hexadecimal digits")
    root = extensions_root(kdk)
    pci = f"0x{device_id}1002"
    bundles = {name: inspect_bundle(root, name, pci) for name in REQUIRED}
    bundles.update({name: inspect_bundle(root, name, None) for name in SUPPORT})
    framebuffer = root / "AMDRadeonX6000Framebuffer.kext/Contents/Info.plist"
    fb_info = plistlib.loads(framebuffer.read_bytes())
    dependency = fb_info.get("OSBundleLibraries", {})
    if "com.apple.AppleGraphicsDeviceControl" not in dependency:
        raise ValueError("framebuffer does not declare AppleGraphicsDeviceControl dependency")
    agdc = bundles["AppleGraphicsControl.kext/Contents/PlugIns/AppleGraphicsDeviceControl.kext"]
    if agdc["bundle_id"] != "com.apple.AppleGraphicsDeviceControl":
        raise ValueError("AppleGraphicsDeviceControl bundle ID mismatch")
    return {
        "status": "donor-kernel-preflight-passed",
        "scope": "read-only KDK inspection; no HAO integration, userspace or hardware claim",
        "device": f"1002:{device_id}",
        "kdk_directory": kdk.name,
        "bundles": bundles,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kdk", type=Path, required=True, help="locally obtained Tahoe KDK directory")
    parser.add_argument("--device-id", default="73bf", help="Navi 21 PCI device ID (default: 73bf)")
    args = parser.parse_args()
    try:
        report = inspect(args.kdk, args.device_id.lower())
    except (OSError, ValueError, plistlib.InvalidFileException, subprocess.CalledProcessError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
