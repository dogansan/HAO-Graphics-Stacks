#!/usr/bin/env python3
"""Stage a sanitized Tahoe Z790 hardware reference for the HAO board builder.

This output is an input to HAO's board_reference stage, not a bootable HAO EFI.
Only paths enabled by the supplied Tahoe config are copied from the user's
local EFI. The complete input EFI and its alternate configs are never copied.
"""

import argparse
import hashlib
import json
import plistlib
import shutil
import subprocess
import zipfile
from pathlib import Path

OPENCORE_SHA256 = '2608743afe81001114a85b6fba6555edbc43813b82538e1f70220aeb0662d8be'
APFS_SHA256 = 'b671a487460b26bc5db0f7f3e7149d40f0c0c53a9e42930ba9081286d178162d'
FORBIDDEN = ('a2x', 'nullmoth', 'nmx', 'agdpfix', 'nootrx', 'nvmeblocker',
             'efiruntime', 'efinvram', 'nativeusbhidroute', 'smbios.kext')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def copy_file(source, destination):
    if source.is_symlink() or not source.is_file():
        raise ValueError(f'missing regular input: {source}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def copy_tree(source, destination):
    if not source.is_dir():
        raise ValueError(f'missing input directory: {source}')
    if any(path.is_symlink() for path in source.rglob('*')):
        raise ValueError(f'symlink inside input directory: {source}')
    shutil.copytree(source, destination)


def safe_relative(value):
    path = Path(value)
    if path.is_absolute() or '..' in path.parts or not path.parts:
        raise ValueError(f'unsafe EFI relative path: {value}')
    return path


def strip_mod_only(config):
    for section in ('ACPI', 'Booter'):
        value = config[section]['Quirks'].pop('EnableForAll', False)
        if value is not False:
            raise ValueError(f'unexpected {section}/Quirks/EnableForAll')
    value = config['Misc']['Boot'].pop('SkipCustomEntryCheck', False)
    if value is not False:
        raise ValueError('unexpected Misc/Boot/SkipCustomEntryCheck')
    for entry in config['UEFI']['Drivers']:
        value = entry.pop('HideVerbose', False)
        if value is not False:
            raise ValueError('unexpected UEFI/Drivers/HideVerbose')


def sanitize_identity(config):
    platform = config['PlatformInfo']
    generic = platform['Generic']
    if generic.get('SystemProductName') != 'MacPro7,1':
        raise ValueError('reference must use MacPro7,1')
    generic['SystemSerialNumber'] = 'SERIAL000000'
    generic['MLB'] = '00000000000000000'
    generic['SystemUUID'] = '00000000-0000-0000-0000-000000000000'
    generic['ROM'] = bytes(6)
    generic.pop('CustomUUID', None)
    for section in ('DataHub', 'PlatformNVRAM', 'SMBIOS'):
        fields = platform[section]
        for key in fields:
            if 'SerialNumber' in key or key == 'MLB':
                fields[key] = 'SERIAL000000' if key != 'MLB' else '00000000000000000'
            elif key == 'SystemUUID':
                fields[key] = '00000000-0000-0000-0000-000000000000'
            elif key == 'ROM':
                fields[key] = bytes(6)
    apple_nvram = config.get('NVRAM', {}).get('Add', {}).get(
        '7C436110-AB2A-4BBB-A880-FE41995C9F82', {})
    apple_nvram.pop('bluetoothInternalControllerInfo', None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-efi', 'config', 'opencore', 'apfs-driver', 'ocvalidate', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    source = args.source_efi.resolve()
    out = args.out.absolute()
    if out.exists():
        raise ValueError(f'output exists: {out}')
    if sha(args.opencore) != OPENCORE_SHA256:
        raise ValueError('OpenCore archive differs from pinned 1.0.5 RELEASE')
    if sha(args.apfs_driver) != APFS_SHA256:
        raise ValueError('APFS driver differs from inspected 25G342 donor')
    config = plistlib.loads(args.config.read_bytes())
    strip_mod_only(config)
    sanitize_identity(config)
    enabled_kexts = [x['BundlePath'] for x in config['Kernel']['Add'] if x['Enabled']]
    if any(any(word in path.lower() for word in FORBIDDEN) for path in enabled_kexts):
        raise ValueError('input config enables an A2X/NullMoth component')
    boot_args = config.get('NVRAM', {}).get('Add', {}).get(
        '7C436110-AB2A-4BBB-A880-FE41995C9F82', {}).get('boot-args', '')
    if any(word in boot_args.lower() for word in ('a2x', 'nullmoth')):
        raise ValueError('input config contains A2X/NullMoth boot arguments')

    oc = out / 'EFI' / 'OC'
    with zipfile.ZipFile(args.opencore) as release:
        for member in ('BOOT/BOOTx64.efi', 'OC/OpenCore.efi', 'OC/Drivers/OpenRuntime.efi'):
            destination = out / 'EFI' / member
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(release.read('X64/EFI/' + member))
    oc.mkdir(parents=True, exist_ok=True)
    (oc / 'config.plist').write_bytes(plistlib.dumps(config, sort_keys=False))
    for entry in config['ACPI']['Add']:
        if entry['Enabled']:
            path = safe_relative(entry['Path'])
            copy_file(source / 'OC' / 'ACPI' / path, oc / 'ACPI' / path)
    for entry in config['UEFI']['Drivers']:
        if entry['Enabled'] and entry['Path'] != 'OpenRuntime.efi':
            path = safe_relative(entry['Path'])
            copy_file(source / 'OC' / 'Drivers' / path, oc / 'Drivers' / path)
    copy_file(args.apfs_driver, oc / 'Drivers' / 'apfs_aligned.efi')
    for entry in config['Misc']['Tools']:
        if entry['Enabled']:
            path = safe_relative(entry['Path'])
            copy_file(source / 'OC' / 'Tools' / path, oc / 'Tools' / path)
    for path in enabled_kexts:
        top = safe_relative(path).parts[0]
        destination = oc / 'Kexts' / top
        if not destination.exists():
            copy_tree(source / 'OC' / 'Kexts' / top, destination)
    copy_tree(source / 'OC' / 'Resources', oc / 'Resources')

    result = subprocess.run([str(args.ocvalidate), str(oc / 'config.plist')],
                            capture_output=True, text=True)
    if result.returncode:
        raise ValueError('matching ocvalidate rejected output:\n' + result.stdout + result.stderr)
    files = {str(path.relative_to(out)): sha(path)
             for path in sorted(out.rglob('*')) if path.is_file()}
    (out / 'manifest.json').write_text(json.dumps({
        'status': 'hardware reference only; HAO BootKC binding and physical test pending',
        'source_config_sha256': sha(args.config),
        'opencore_archive_sha256': OPENCORE_SHA256,
        'apfs_driver_sha256': APFS_SHA256,
        'files': files,
    }, indent=2, sort_keys=True) + '\n')
    print(f'Validated {len(files)} files in {out}')


if __name__ == '__main__':
    main()
