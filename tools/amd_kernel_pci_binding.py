#!/usr/bin/env python3
"""Audit stock AMD PCI personalities or stage a narrow Navi 21 ID trial.

Run only against a separate, offline Tahoe 25G342 kext tree before kmutil
links the Golden Gate BootKC. This does not prove that the binary supports the
card or that a physical display will work.
"""

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import re
import subprocess


EXPECTED = {
    'AMDRadeonX6000.kext': 'b23242e2202383f7f7fe2dbc053fbf211a18298065e8fe752bf68064bb10ab98',
    'AMDRadeonX6000Framebuffer.kext': '1b28b9aab877c4b3362edabde5a512d45d0cf97c10611b034c8ea53995a9f573',
    'AMDRadeonX6000HWServices.kext': 'c6dcc67430bbbff1490e7101d395b3dbcfe248c10adc889efd59dd1689810bf0',
}
NAVI21 = {
    'AMDRadeonX6000.kext': ('AMDNavi21GraphicsAccelerator',),
    'AMDRadeonX6000Framebuffer.kext': ('AMDGPUWrangler', 'AMDRadeonNavi21Controller'),
    'AMDRadeonX6000HWServices.kext': ('AMD Radeon X6000 HW Services',),
}
STOCK = {
    '73bf': NAVI21,
    '73ff': {
        'AMDRadeonX6000.kext': ('AMDNavi23GraphicsAccelerator',),
        'AMDRadeonX6000Framebuffer.kext': ('AMDGPUWrangler', 'AMDRadeonNavi23Controller'),
        'AMDRadeonX6000HWServices.kext': ('AMD Radeon X6000 HW Services',),
    },
    '67df': {
        'AMDRadeonX4000.kext': ('AMDEllesmereGraphicsAccelerator',),
        'AMD9500Controller.kext': ('AtiGpuWrangler', 'Controller'),
        'AMDRadeonX4000HWServices.kext': ('AMD Radeon X4000 Polaris Services',),
    },
    **{device: {
        'AMDRadeonX4000.kext': ('AMDBaffinGraphicsAccelerator',),
        'AMD9500Controller.kext': ('AtiGpuWrangler', 'Controller'),
        'AMDRadeonX4000HWServices.kext': ('AMD Radeon X4000 Polaris Services',),
    } for device in ('67ef', '67ff', '67e3')},
    '687f': {
        'AMDRadeonX5000.kext': ('AMDVega10GraphicsAccelerator',),
        'AMD10000Controller.kext': ('AtiGpuWrangler', 'Controller'),
        'AMDRadeonX5000HWServices.kext': ('AMD Radeon X5000 HW Services',),
    },
}
TRIAL = {'73af', '73a5'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(message):
    raise ValueError(message)


def inspect(root, device, apply):
    if not root.is_dir() or root.is_symlink():
        fail('kext root must be a real directory')
    resolved = root.resolve()
    if resolved in (Path('/System/Library/Extensions'), Path('/Library/Extensions')):
        fail('refusing the live system kext directory')
    if device in TRIAL:
        mapping = NAVI21
    else:
        mapping = STOCK[device]
    token = f'0x{device.upper()}1002'
    result = {'donor': 'Tahoe 25G342', 'effective_pci_id': f'1002:{device}',
              'mode': 'offline personality trial' if device in TRIAL else 'stock personality audit',
              'files': {}, 'physical_result': 'not tested'}
    changes = []
    for kext, personalities in mapping.items():
        bundle = root / kext
        info = bundle / 'Contents/Info.plist'
        if bundle.is_symlink() or not info.is_file() or info.is_symlink():
            fail(f'missing or linked KDK bundle: {kext}')
        before = sha(info)
        if kext in EXPECTED and before != EXPECTED[kext]:
            fail(f'{kext} Info.plist differs from the pinned 25G342 KDK')
        data = plistlib.loads(info.read_bytes())
        if data.get('CFBundleVersion') != '7.0.1':
            fail(f'unexpected {kext} bundle version')
        rows = {}
        for name in personalities:
            personality = data.get('IOKitPersonalities', {}).get(name)
            if not isinstance(personality, dict):
                fail(f'{kext} lacks personality {name}')
            match = personality.get('IOPCIMatch')
            if not isinstance(match, str) or not re.fullmatch(r'0x[0-9A-Fa-f]{8}(?: +0x[0-9A-Fa-f]{8})*', match):
                fail(f'{kext}:{name} has unexpected IOPCIMatch syntax')
            present = token.lower() in match.lower().split()
            rows[name] = 'already matched' if present else 'candidate addition'
            if not present:
                if device not in TRIAL:
                    fail(f'stock {device} missing from {kext}:{name}')
                personality['IOPCIMatch'] = match + ' ' + token
        result['files'][kext] = {'info_sha256_before': before, 'personalities': rows}
        if any(value == 'candidate addition' for value in rows.values()):
            changes.append((bundle, info, data))
    if apply:
        if device not in TRIAL or not changes:
            fail('apply is reserved for missing 73af/73a5 matches')
        for bundle, info, data in changes:
            info.write_bytes(plistlib.dumps(data, sort_keys=False))
            subprocess.run(['/usr/bin/codesign', '--force', '--deep', '--sign', '-', str(bundle)], check=True)
            subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(bundle)], check=True)
            result['files'][bundle.name]['info_sha256_after'] = sha(info)
        result['mode'] = 'offline plists amended and kexts ad-hoc signed; BootKC not built'
    else:
        result['note'] = 'read-only; no file changed'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kext-root', type=Path, required=True)
    parser.add_argument('--device-id', choices=sorted(set(STOCK) | TRIAL), required=True)
    parser.add_argument('--apply', action='store_true', help='amend only an offline 73af/73a5 tree')
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.kext_root, args.device_id, args.apply), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, plistlib.InvalidFileException, subprocess.CalledProcessError) as error:
        parser.exit(1, f'FAIL: {error}\n')


if __name__ == '__main__':
    main()
