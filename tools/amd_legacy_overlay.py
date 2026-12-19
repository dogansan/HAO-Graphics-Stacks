#!/usr/bin/env python3
"""Build local 25G342 Polaris or Vega 10 userspace for HAO 26B131 review.

This does not edit an installation, HAO checkout, EFI or disk. Apple-derived
output stays on the owner's machine and is never part of this repository.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import plistlib
import shutil
import struct
import subprocess
import sys
import tempfile

from navi21_overlay import (AMD_SHARED_CACHE_IMAGES, CHECKER_SHA256,
                            EXTRACTOR_SHA256, run, set_x86_64_subtype, sha,
                            sign)


EXT = Path('System/Library/Extensions')
COMMON_BUNDLES = ('AMDRadeonX5000Shared.bundle', 'AMDShared.bundle',
                  'AMDRadeonVADriver2.bundle')
INFO_HASHES = {
    'AMDMTLBronzeDriver.bundle': '311c7ffa5547b3b697e279b17f7d23496fa19f4b721508f9eed6dec668c59999',
    'AMDRadeonX5000MTLDriver.bundle': '1f8cf2ca2ba454a13915ff1e230daca0e3ab2c9be80028dc22392a163f67206e',
    'AMDRadeonX5000Shared.bundle': 'bdcf59d4c2d0472054b59b892ff4e4df3ad0e177748a69d71457cc24ae4797c8',
    'AMDShared.bundle': '9c5293208f84a97c4be61e20d5881d215dd11fc33c8f6c5509e8df35c5bd1778',
    'AMDRadeonX4000GLDriver.bundle': '2884cd92d1c486a68434ed952712a155cdceba6b2cb2c6faf7ef15d3c5f7ea7c',
    'AMDRadeonX5000GLDriver.bundle': '7633d8838175eef4c4a02e93c254e2e6e2baa1e09dc0ab32a42e7a46f7ebc03e',
    'AMDRadeonVADriver2.bundle': 'ac7dfa26ce8c337666e368e02967e70e6743633ebbadd738f1abb7919c7cfac0',
}
FAMILIES = {
    'polaris-67xx': {
        'pci_ids': ('67df', '67ef', '67ff', '67e3'),
        'metal': 'AMDMTLBronzeDriver.bundle',
        'gl': 'AMDRadeonX4000GLDriver.bundle',
        'gl_library': 'ATIRadeonX4000SCLib.dylib',
        'kernel': ('AMDRadeonX4000.kext', 'AMD9500Controller.kext',
                   'AMDRadeonX4000HWServices.kext'),
    },
    'vega10-687f': {
        'pci_ids': ('687f',),
        'metal': 'AMDRadeonX5000MTLDriver.bundle',
        'gl': 'AMDRadeonX5000GLDriver.bundle',
        'gl_library': 'ATIRadeonX5000SCLib.dylib',
        'kernel': ('AMDRadeonX5000.kext', 'AMD10000Controller.kext',
                   'AMDRadeonX5000HWServices.kext'),
    },
}
BRONZE_EXTRACTED_SHA256 = '5c78e3c5b4b9990b82a0b01ae6550c25b30a48953a747a92f748b67a13069596'


def repair_bronze_symbol_sections(path):
    """Remap n_sect after the pinned extractor drops one empty section header.

    The 25G342 Bronze cache image has exports in sections after that header.
    Its extracted symbol table retains their old indices. Each changed
    symbol must identify exactly one section by its unchanged address.
    """
    if sha(path) != BRONZE_EXTRACTED_SHA256:
        raise ValueError('Bronze extraction differs from the checked 25G342 image')
    data = bytearray(path.read_bytes())
    if struct.unpack_from('<I', data)[0] != 0xFEEDFACF:
        raise ValueError('Bronze extraction is not thin 64-bit Mach-O')
    commands = struct.unpack_from('<I', data, 16)[0]
    offset = 32
    sections = []
    symbols = None
    for _ in range(commands):
        command, size = struct.unpack_from('<II', data, offset)
        if size < 8 or offset + size > len(data):
            raise ValueError('Bronze load command extends beyond file')
        if command == 0x19:  # LC_SEGMENT_64
            count = struct.unpack_from('<I', data, offset + 64)[0]
            if 72 + count * 80 > size:
                raise ValueError('Bronze segment has invalid section count')
            for index in range(count):
                start, length = struct.unpack_from('<QQ', data, offset + 72 + index * 80 + 32)
                sections.append((start, start + length))
        elif command == 0x02:  # LC_SYMTAB
            symbols = struct.unpack_from('<4I', data, offset + 8)
        offset += size
    if symbols is None:
        raise ValueError('Bronze extraction lacks LC_SYMTAB')
    symoff, nsyms, _, _ = symbols
    if symoff + nsyms * 16 > len(data):
        raise ValueError('Bronze symbol table extends beyond file')
    changed = 0
    for index in range(nsyms):
        entry = symoff + index * 16
        type_code, old_section = struct.unpack_from('<BB', data, entry + 4)
        if type_code & 0x0E != 0x0E:  # N_SECT only
            continue
        value = struct.unpack_from('<Q', data, entry + 8)[0]
        matches = [number for number, (start, end) in enumerate(sections, 1)
                   if start <= value < end]
        if len(matches) == 1 and old_section != matches[0]:
            data[entry + 5] = matches[0]
            changed += 1
        elif not matches and old_section > len(sections):
            raise ValueError('Bronze symbol refers to missing section without an address match')
    if changed != 362:
        raise ValueError(f'Bronze symbol repair changed {changed} entries, expected 362')
    path.write_bytes(data)
    return {'symbols_reindexed': changed, 'sha256_after': sha(path)}


def images(spec):
    return (
        f"{spec['metal']}/Contents/MacOS/{spec['metal'][:-7]}",
        'AMDRadeonX5000Shared.bundle/Contents/MacOS/AMDRadeonX5000Shared',
        f"{spec['gl']}/Contents/MacOS/{spec['gl_library']}",
        'AMDRadeonVADriver2.bundle/Contents/MacOS/AMDRadeonVADriver2',
        *AMD_SHARED_CACHE_IMAGES,
    )


def extract(python, extractor, checker, cache, relative, destination, reports):
    report = reports / (destination.name + '.json')
    environment = dict(os.environ, LC_ALL='en_US.ISO8859-1', PYTHONUTF8='0')
    subprocess.run([str(python), '-I', str(extractor), 'extract', str(cache),
                    'x86_64h', '/' + str(EXT / relative), str(destination),
                    '--report', str(report)], check=True, capture_output=True,
                   env=environment)
    repair = None
    if relative == 'AMDMTLBronzeDriver.bundle/Contents/MacOS/AMDMTLBronzeDriver':
        repair = repair_bronze_symbol_sections(destination)
    checked = subprocess.run([str(python), str(checker), str(destination),
                              str(report)], capture_output=True,
                             text=True, env=environment)
    if not checked.stdout:
        raise ValueError(f'{relative}: structural checker failed: {checked.stderr.strip()}')
    result = json.loads(checked.stdout)
    unexpected = [error for error in result['errors']
                  if not error.startswith('instruction Ivy Bridge lacks:')]
    if unexpected:
        raise ValueError(f'{relative}: structural check failed: {unexpected[:3]}')
    return {'sha256_unsigned': sha(destination), 'symbol_repair': repair,
            'ivy_bridge_warnings': len(result['errors']),
            'decoding_artifacts': len(result['decoding_artifacts'])}


def build(args):
    spec = FAMILIES[args.family]
    source, cache, out = args.donor_extensions, args.cache, args.out
    checker = args.extractor.with_name('check.py')
    if out.exists() or out.is_symlink():
        raise ValueError('output already exists')
    protected = [Path('/System'), Path('/Library'), Path('/usr'),
                 source.resolve(), cache.resolve()]
    if args.amdshared_template:
        protected.append(args.amdshared_template.resolve())
    if any(out.resolve().is_relative_to(path) for path in protected):
        raise ValueError('output must be outside installed system and donor inputs')
    if not source.is_dir() or not (cache / 'dyld_shared_cache_x86_64h').is_file():
        raise ValueError('missing Tahoe donor extensions or x86_64h cache')
    if plistlib.loads((cache / 'SystemVersion.plist').read_bytes())['ProductBuildVersion'] != '25G342':
        raise ValueError('expected Tahoe 25G342 cache')
    if sha(args.extractor) != EXTRACTOR_SHA256 or sha(checker) != CHECKER_SHA256:
        raise ValueError('extractor/checker differ from pinned HAO tools')
    bundles = (spec['metal'], spec['gl'], *COMMON_BUNDLES)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.amd-legacy-overlay-', dir=out.parent) as temp:
        stage = Path(temp) / 'overlay'
        root = stage / EXT
        reports = stage / 'extraction-reports'
        reports.mkdir(parents=True)
        for bundle in bundles:
            original = source / bundle
            if bundle == 'AMDShared.bundle' and not (original / 'Contents/Info.plist').is_file():
                original = args.amdshared_template
            if original is None or not (original / 'Contents/Info.plist').is_file():
                raise ValueError(f'missing 25G342 bundle shell: {bundle}')
            if sha(original / 'Contents/Info.plist') != INFO_HASHES[bundle]:
                raise ValueError(f'25G342 bundle metadata differs: {bundle}')
            if any(path.is_symlink() for path in original.rglob('*')):
                raise ValueError(f'unexpected donor symlink: {bundle}')
            shutil.copytree(original, root / bundle,
                            ignore=shutil.ignore_patterns('_CodeSignature'))
        extracted = {}
        for relative in images(spec):
            destination = root / relative
            if destination.exists():
                if relative not in AMD_SHARED_CACHE_IMAGES:
                    raise ValueError(f'cache-only image already exists: {relative}')
                continue
            extracted[relative] = extract(args.python, args.extractor, checker,
                                          cache, relative, destination, reports)
        rewrites = (f"{spec['gl']}/Contents/MacOS/{spec['gl'][:-7]}",
                    'AMDShared.bundle/Contents/PlugIns/libAMDNTPlugin.dylib')
        for relative in rewrites:
            set_x86_64_subtype(root / relative)
        signed = {}
        for bundle in bundles:
            folder = root / bundle
            main_name = plistlib.loads((folder / 'Contents/Info.plist').read_bytes())['CFBundleExecutable']
            main = folder / 'Contents/MacOS' / main_name
            machos = []
            for path in folder.rglob('*'):
                if path.is_file():
                    with path.open('rb') as stream:
                        if stream.read(4) == b'\xcf\xfa\xed\xfe':
                            machos.append(path)
            if main not in machos:
                raise ValueError(f'missing Mach-O bundle main executable: {bundle}')
            machos.remove(main)
            for path in sorted(machos, key=lambda p: (-len(p.parts), str(p))) + [main]:
                sign(path)
                signed[str(path.relative_to(stage))] = None
            sign(folder)
            run('/usr/bin/codesign', '--verify', '--deep', '--strict', folder)
        signed = {relative: sha(stage / relative) for relative in signed}
        dependencies = set()
        missing = set()
        for relative in signed:
            linked = run('/usr/bin/otool', '-L', stage / relative).stdout
            for line in linked.splitlines()[1:]:
                dependency = line.strip().split(' (compatibility version', 1)[0]
                if dependency.startswith(('/System/Library/Extensions/AMD',
                                          '/System/Library/Extensions/ATI')):
                    dependencies.add(dependency)
                    if not (stage / dependency.lstrip('/')).is_file():
                        missing.add(dependency)
        if missing:
            raise ValueError('missing AMD dependencies: ' + ', '.join(sorted(missing)))
        manifest = {
            'status': 'offline-candidate-only; HAO image and physical boot untested',
            'family': args.family, 'pci_ids': ['1002:' + x for x in spec['pci_ids']],
            'donor': 'Tahoe 25G342', 'target': 'HAO Golden Gate 26B131',
            'kernel_kexts_to_verify_in_final_image': list(spec['kernel']),
            'bundles': list(bundles), 'bundle_info_sha256': {b: INFO_HASHES[b] for b in bundles},
            'extractor_sha256': EXTRACTOR_SHA256, 'checker_sha256': CHECKER_SHA256,
            'extracted': extracted, 'subtype_rewrites': list(rewrites),
            'signed_files_sha256': signed,
            'amd_extension_dependencies_present': sorted(dependencies),
        }
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
        stage.rename(out)
    print(f'Built local {args.family} userspace overlay: {out}')
    print('No installed system, EFI, image or disk was changed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    if sys.version_info < (3, 11):
        parser.error('Python 3.11 or newer is required (3.12 used for the pinned local build)')
    parser.add_argument('--family', choices=tuple(FAMILIES), required=True)
    parser.add_argument('--donor-extensions', type=Path, required=True)
    parser.add_argument('--amdshared-template', type=Path)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--extractor', type=Path, required=True)
    parser.add_argument('--python', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError,
            plistlib.InvalidFileException, json.JSONDecodeError) as error:
        parser.exit(1, f'FAIL: {error}\n')


if __name__ == '__main__':
    main()
