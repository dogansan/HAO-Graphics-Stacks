#!/usr/bin/env python3
"""Package a checked Polaris/Vega overlay as a local HAO extensions role.

The new role is a file artifact for a board-specific HAO image recipe. This
tool never edits HAO source, a boot EFI, an installed volume or a disk.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import plistlib
import shutil
import stat
import subprocess
import sys
import tempfile

from amd_legacy_overlay import EXT, FAMILIES, INFO_HASHES
from navi21_overlay import sha


def fail(message):
    raise ValueError(message)


def check_overlay(overlay, family):
    manifest_path = overlay / 'manifest.json'
    if overlay.is_symlink() or not manifest_path.is_file():
        fail('missing local userspace overlay or manifest')
    data = json.loads(manifest_path.read_text())
    spec = FAMILIES[family]
    expected_bundles = {spec['metal'], spec['gl'],
                        'AMDRadeonX5000Shared.bundle', 'AMDShared.bundle',
                        'AMDRadeonVADriver2.bundle'}
    if (data.get('family') != family or data.get('donor') != 'Tahoe 25G342' or
            data.get('target') != 'HAO Golden Gate 26B131' or
            set(data.get('bundles', [])) != expected_bundles or
            data.get('bundle_info_sha256') != {name: INFO_HASHES[name]
                                               for name in expected_bundles}):
        fail('userspace overlay does not match the selected 25G342 family')
    signed = data.get('signed_files_sha256', {})
    if not signed or any(not (overlay / path).is_file() or
                         sha(overlay / path) != digest
                         for path, digest in signed.items()):
        fail('userspace overlay has missing or changed signed executables')
    for name in expected_bundles:
        bundle = overlay / EXT / name
        if (not bundle.is_dir() or bundle.is_symlink() or
                any(path.is_symlink() for path in bundle.rglob('*')) or
                sha(bundle / 'Contents/Info.plist') != INFO_HASHES[name]):
            fail(f'userspace bundle shell differs: {name}')
        subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict',
                        str(bundle)], check=True, capture_output=True)
    return data


def package(stock, overlay, output, family):
    data = check_overlay(overlay, family)
    stock_manifest = json.loads((stock / 'manifest.json').read_text())
    if (stock_manifest.get('schema') != 1 or
            stock_manifest.get('operation') != 'extensions' or
            stock_manifest.get('origin', {}).get('build') != '25G342' or
            stock_manifest.get('replacement_policy') != 'replace-maximal-declared-roots'):
        fail('stock HAO extensions role has unexpected provenance')
    rows = {row['path']: copy.deepcopy(row) for row in stock_manifest['entries']}
    if len(rows) != len(stock_manifest['entries']):
        fail('stock extensions manifest has duplicate paths')
    stock_payload = stock / 'payload/extensions'
    for row in stock_manifest['entries']:
        path = stock_payload / row['path']
        if row['kind'] == 'file':
            if not path.is_file() or path.is_symlink() or sha(path) != row['sha256']:
                fail(f'stock extension file differs from its manifest: {row["path"]}')
        elif row['kind'] == 'directory':
            if not path.is_dir() or path.is_symlink():
                fail(f'stock extension directory differs from its manifest: {row["path"]}')
        elif row['kind'] == 'symlink':
            if not path.is_symlink() or os.readlink(path) != row['link_target']:
                fail(f'stock extension link differs from its manifest: {row["path"]}')
        else:
            fail(f'unknown stock extension entry: {row["path"]}')
    added_expected = {str(EXT / name) for name in data['extracted']}
    changed_expected = ({str(EXT / name) for name in data['subtype_rewrites']} |
                        {str(EXT / name / 'Contents/_CodeSignature/CodeResources')
                         for name in data['bundles']})
    added = set()
    changed = set()
    subprocess.run(['/usr/bin/ditto', str(stock), str(output)], check=True)
    for name in data['bundles']:
        old = stock / 'payload/extensions' / EXT / name
        new = overlay / EXT / name
        if not old.is_dir():
            fail(f'stock HAO role lacks the Tahoe bundle shell: {name}')
        before = {path.relative_to(old): path for path in old.rglob('*') if path.is_file()}
        after = {path.relative_to(new): path for path in new.rglob('*') if path.is_file()}
        if before.keys() - after.keys():
            fail(f'overlay omits a stock file: {name}')
        for relative, source in after.items():
            logical = EXT / name / relative
            key = logical.as_posix()
            prior = before.get(relative)
            if prior is None:
                if key not in added_expected or key in rows:
                    fail(f'unexpected new overlay file: {key}')
                added.add(key)
            elif sha(source) != sha(prior):
                if key not in changed_expected or key not in rows:
                    fail(f'unexpected modified overlay file: {key}')
                changed.add(key)
            else:
                continue
            destination = output / 'payload/extensions' / logical
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            if prior is None:
                os.chmod(destination, 0o755)
                rows[key] = dict(role='extensions', path=key, kind='file',
                                 size=destination.stat().st_size, sha256=sha(destination),
                                 uid=0, gid=0, mode='755', flags='80020',
                                 mtime_ns=None, xattrs={},
                                 metadata_source='25G342 sibling executable',
                                 source=family + '-overlay/' + key)
            else:
                os.chmod(destination, stat.S_IMODE(prior.stat().st_mode))
                rows[key]['size'] = destination.stat().st_size
                rows[key]['sha256'] = sha(destination)
                rows[key]['source'] = family + '-overlay/' + key
                rows[key]['transformation'] = '25G342 signed ' + family + ' candidate'
            if key in data['signed_files_sha256'] and rows[key]['sha256'] != data['signed_files_sha256'][key]:
                fail(f'signed file differs during packaging: {key}')
    if added != added_expected or changed != changed_expected:
        fail(f'overlay delta incomplete: added {len(added)}/{len(added_expected)}, '
             f'changed {len(changed)}/{len(changed_expected)}')
    stock_manifest['entries'] = [rows[key] for key in sorted(rows)]
    selected = list(rows.values())
    stock_manifest['totals']['extensions'] = dict(
        files=sum(row['kind'] == 'file' for row in selected),
        symlinks=sum(row['kind'] == 'symlink' for row in selected),
        directories=sum(row['kind'] == 'directory' for row in selected),
        regular_bytes=sum(row['size'] for row in selected if row['kind'] == 'file'))
    stock_manifest['amd_legacy_overlay'] = {
        'family': family, 'stock_manifest_sha256': sha(stock / 'manifest.json'),
        'overlay_manifest_sha256': sha(overlay / 'manifest.json'),
        'signed_files_sha256': data['signed_files_sha256'],
        'added_paths': sorted(added), 'modified_paths': sorted(changed),
    }
    (output / 'manifest.json').write_text(json.dumps(stock_manifest, indent=2, sort_keys=True) + '\n')
    (output / 'build.json').write_text(json.dumps({
        'operation': 'amd-legacy-extensions', 'family': family,
        'donor': '25G342', 'target': '26B131',
        'manifest_sha256': sha(output / 'manifest.json'),
        'scope': 'file-only HAO extensions role; no image, EFI or physical result',
    }, indent=2, sort_keys=True) + '\n')
    for name in data['bundles']:
        subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict',
                        str(output / 'payload/extensions' / EXT / name)],
                       check=True, capture_output=True)
    return stock_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    if sys.version_info < (3, 11):
        parser.error('Python 3.11 or newer is required (3.12 used for the pinned local build)')
    parser.add_argument('--family', choices=tuple(FAMILIES), required=True)
    parser.add_argument('--stock-role', type=Path, required=True)
    parser.add_argument('--overlay', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error('output already exists')
    if not args.stock_role.is_dir() or args.stock_role.is_symlink():
        parser.error('stock role is absent or a symlink')
    if args.out.resolve().is_relative_to(args.stock_role.resolve()) or \
       args.out.resolve().is_relative_to(args.overlay.resolve()):
        parser.error('output must be outside the stock role and overlay')
    if any(args.out.resolve().is_relative_to(root) for root in
           (Path('/System'), Path('/Library'), Path('/usr'))):
        parser.error('output must be a separate file artifact, not an installed system path')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix='.amd-legacy-role-', dir=args.out.parent) as temp:
            staged = Path(temp) / 'role'
            record = package(args.stock_role, args.overlay, staged, args.family)
            staged.rename(args.out)
        print(json.dumps({
            'status': 'offline HAO extensions role; image and physical boot untested',
            'family': args.family, 'path': str(args.out),
            'manifest_sha256': sha(args.out / 'manifest.json'),
            'added_files': len(record['amd_legacy_overlay']['added_paths']),
            'modified_files': len(record['amd_legacy_overlay']['modified_paths']),
        }, indent=2))
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError,
            plistlib.InvalidFileException, json.JSONDecodeError) as error:
        parser.exit(1, f'FAIL: {error}\n')


if __name__ == '__main__':
    main()
