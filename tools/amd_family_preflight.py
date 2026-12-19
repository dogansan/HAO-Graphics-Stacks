#!/usr/bin/env python3
"""Read-only 25G342 KDK check for Navi 23, Polaris and Vega 10 inputs.

A pass establishes donor inventory only: no userspace, HAO boot or RenderBox
behavior is inferred. No file in the KDK or installed system is changed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import sys


SUPPORT = (
    'AMDSupport.kext',
    'AppleGraphicsControl.kext/Contents/PlugIns/AppleGraphicsDeviceControl.kext',
    'AppleGraphicsControl.kext/Contents/PlugIns/AppleGraphicsDevicePolicy.kext',
    'AppleGraphicsPowerManagement.kext',
)
FAMILIES = {
    'navi23': {
        'ids': {'73ff': 'AMDNavi23GraphicsAccelerator'},
        'accelerator': 'AMDRadeonX6000.kext',
        'controller': ('AMDRadeonX6000Framebuffer.kext', 'AMDRadeonNavi23Controller'),
        'services': ('AMDRadeonX6000HWServices.kext', 'AMD Radeon X6000 HW Services'),
        'hwlibs': 'AMDRadeonX6000HWServices.kext/Contents/PlugIns/AMDRadeonX6000HWLibs.kext',
    },
    'polaris': {
        'ids': {
            '67df': 'AMDEllesmereGraphicsAccelerator',
            '67ef': 'AMDBaffinGraphicsAccelerator',
            '67ff': 'AMDBaffinGraphicsAccelerator',
            '67e3': 'AMDBaffinGraphicsAccelerator',
        },
        'accelerator': 'AMDRadeonX4000.kext',
        'controller': ('AMD9500Controller.kext', 'Controller'),
        'services': ('AMDRadeonX4000HWServices.kext', 'AMD Radeon X4000 Polaris Services'),
        'hwlibs': 'AMDRadeonX4000HWServices.kext/Contents/PlugIns/AMDRadeonX4000HWLibs.kext',
    },
    'vega10': {
        'ids': {'687f': 'AMDVega10GraphicsAccelerator'},
        'accelerator': 'AMDRadeonX5000.kext',
        'controller': ('AMD10000Controller.kext', 'Controller'),
        'services': ('AMDRadeonX5000HWServices.kext', 'AMD Radeon X5000 HW Services'),
        'hwlibs': 'AMDRadeonX5000HWServices.kext/Contents/PlugIns/AMDRadeonX5000HWLibs.kext',
    },
}


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def bundle_record(root: Path, relative: str, personality,
                  pci_token) -> dict:
    bundle = root / relative
    info_path = bundle / 'Contents/Info.plist'
    info = plistlib.loads(info_path.read_bytes())
    executable_name = info.get('CFBundleExecutable')
    if not isinstance(executable_name, str):
        raise ValueError(f'{relative}: missing CFBundleExecutable')
    executable = bundle / 'Contents/MacOS' / executable_name
    archs = subprocess.run(['/usr/bin/lipo', '-archs', str(executable)],
                           check=True, capture_output=True, text=True).stdout.split()
    if 'x86_64' not in archs:
        raise ValueError(f'{relative}: no x86_64 executable')
    result = {
        'bundle_id': info.get('CFBundleIdentifier'),
        'version': info.get('CFBundleVersion'),
        'architectures': archs,
        'executable_sha256': sha(executable),
    }
    if personality:
        entry = info.get('IOKitPersonalities', {}).get(personality)
        if not isinstance(entry, dict):
            raise ValueError(f'{relative}: missing {personality} personality')
        tokens = str(entry.get('IOPCIMatch', '')).lower().split()
        if pci_token not in tokens:
            raise ValueError(f'{relative}/{personality}: no {pci_token} match')
        result['personality'] = personality
        result['io_class'] = entry.get('IOClass')
        result['pci_match'] = pci_token
    return result


def inspect(kdk: Path, family: str, device_id: str) -> dict:
    spec = FAMILIES[family]
    if device_id not in spec['ids']:
        raise ValueError(f'{family}: device ID {device_id} is outside this candidate')
    root = kdk / 'System/Library/Extensions'
    if not root.is_dir():
        root = kdk
    pci = f'0x{device_id}1002'
    selected = {
        spec['accelerator']: spec['ids'][device_id],
        spec['controller'][0]: spec['controller'][1],
        spec['services'][0]: spec['services'][1],
    }
    bundles = {relative: bundle_record(root, relative, name, pci)
               for relative, name in selected.items()}
    for relative in (*SUPPORT, spec['hwlibs']):
        bundles[relative] = bundle_record(root, relative, None, None)
    fb_info = plistlib.loads((root / spec['controller'][0] / 'Contents/Info.plist').read_bytes())
    if 'com.apple.AppleGraphicsDeviceControl' not in fb_info.get('OSBundleLibraries', {}):
        raise ValueError(f'{spec["controller"][0]}: missing AGDC dependency')
    agdc = bundles['AppleGraphicsControl.kext/Contents/PlugIns/AppleGraphicsDeviceControl.kext']
    if agdc['bundle_id'] != 'com.apple.AppleGraphicsDeviceControl':
        raise ValueError('AppleGraphicsDeviceControl bundle ID mismatch')
    return {
        'status': 'donor-kernel-preflight-passed',
        'scope': 'read-only KDK inspection; no HAO integration, userspace or hardware claim',
        'family': family,
        'device': f'1002:{device_id}',
        'donor': 'Tahoe 25G342',
        'kdk_directory': kdk.name,
        'bundles': bundles,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kdk', type=Path, required=True)
    parser.add_argument('--family', choices=tuple(FAMILIES), required=True)
    parser.add_argument('--device-id', required=True, help='four-digit lowercase PCI device ID')
    args = parser.parse_args()
    try:
        report = inspect(args.kdk, args.family, args.device_id.lower())
    except (OSError, ValueError, plistlib.InvalidFileException,
            subprocess.CalledProcessError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
