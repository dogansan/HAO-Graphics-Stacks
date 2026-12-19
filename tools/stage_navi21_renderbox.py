#!/usr/bin/env python3
"""Stage a reviewable RX 6800 XT RenderBox source candidate from pinned X299 code.

This changes files in a new work directory only. --build also asks the copied
X299 builder to produce a local four-file overlay from the caller's 26B131
Apple inputs. It does not patch a system volume or select a boot snapshot.
"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

X299_FILES = {
    'prepare.py': '33d5136c77375773a24560ae38b181507459e67aeac8156f62364bbdb0ab0314',
    'AgentRenderBoxFix.m': 'f2de1610a078c7fbf4f0f91fbad9771c9c8349b6ab4ac2331cab8f0ebdec4ce6',
    'DestinationRead.m': 'b600c4ec561eeed72649bc69e2b89f05a13ae1a9a0b7d6b92894ec6821f2b0a9',
    'DestinationRead.h': '4086912a1ed3c7327cfd5d48672f244104e4530263edba309f2bcb621965e068',
    'RenderBoxSpecialization.inc': 'b90e5b3e382a92aa0e92b1360a279c46f75cfb6d2f4b17c512148fa9261215dd',
    'ShaderDestinations.inc': '02a3bd9cb97158326662bc6689eef0eedc00248652bac460e303602daa992590',
}
PROFILE = 'profiles/StatusRenderBoxFix-SettingsSkip-20261216.m'
DEVICE = 'AMD Radeon RX 6800 XT'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(path, before, after, count):
    data = path.read_text()
    if data.count(before) != count:
        raise ValueError(f'Unexpected source layout: {path} has {data.count(before)} copies of {before!r}')
    path.write_text(data.replace(before, after))


def stage(args):
    source = args.x299.resolve() / 'tools/renderbox'
    if args.output.exists() or args.output.is_symlink():
        raise ValueError('Choose a new, nonexistent output directory')
    for relative, expected in X299_FILES.items():
        if sha(source / relative) != expected:
            raise ValueError(f'X299 RenderBox source changed: {relative}')
    # The candidate is tied to the latest reviewed Settings-exclusion profile.
    if sha(source / PROFILE) != '90c2493476dd6daf1a78b9e861df901b0086bbe87116312a94d05080c2f9f275':
        raise ValueError('X299 status profile changed')
    args.output.mkdir(parents=True)
    staged = args.output / 'source'
    shutil.copytree(source, staged)
    for path in staged.rglob('*.m'):
        data = path.read_text()
        if 'AMD Radeon VII' in data:
            path.write_text(data.replace('AMD Radeon VII', DEVICE))
    replace(staged / 'RenderBoxSpecialization.inc', 'AMD Radeon VII', DEVICE, 1)
    replace(staged / 'RenderBoxSpecialization.inc', '_x299_explicit', '_navi21_explicit', 1)
    # The X299 desktop path must not become a Z790 process exclusion.
    replace(staged / PROFILE,
            '    "/Users/kgp/Applications/Brave Browser Apps.localized/YouTube.app/Contents/MacOS/app_mode_loader",\n',
            '', 1)
    status_text = (staged / PROFILE).read_text()
    (staged / PROFILE).write_text(status_text.replace('HAO X299', 'HAO Navi21')
                                  .replace('Radeon VII unavailable', 'RX 6800 XT unavailable'))
    replace(staged / 'prepare.py', "'x299-renderbox-26b131'", "'navi21-renderbox-26b131-candidate'", 1)
    if args.profile == 'status':
        replace(staged / 'prepare.py', "SOURCE / 'AgentRenderBoxFix.m', SOURCE / 'DestinationRead.m'",
                f"SOURCE / '{PROFILE}', SOURCE / 'DestinationRead.m'", 1)
    if 'AMD Radeon VII' in (staged / 'AgentRenderBoxFix.m').read_text() or \
            'AMD Radeon VII' in (staged / 'RenderBoxSpecialization.inc').read_text():
        raise ValueError('Radeon VII device guard remains in active source')
    record = {
        'status': 'source candidate only; physical Navi 21 rendering not qualified',
        'profile': args.profile,
        'device': DEVICE,
        'x299_source_sha256': X299_FILES,
        'x299_status_profile_sha256': '90c2493476dd6daf1a78b9e861df901b0086bbe87116312a94d05080c2f9f275',
        'staged_sha256': {relative: sha(staged / relative) for relative in X299_FILES},
        'staged_status_profile_sha256': sha(staged / PROFILE),
    }
    (args.output / 'source-record.json').write_text(json.dumps(record, indent=2) + '\n')
    print(f'Staged reviewable Navi 21 source: {staged}')
    if not args.build:
        print('No overlay built; no system files changed')
        return
    for path in (args.hao, args.cache, args.resources):
        if path is None or not path.exists():
            raise ValueError('--build requires existing --hao, --cache and --resources paths')
    overlay = args.output / 'overlay'
    subprocess.run([sys.executable, '-I', '-B', str(staged / 'prepare.py'),
                    str(args.hao), str(args.cache), str(args.resources), str(overlay)], check=True)
    print(f'Built local four-file candidate: {overlay}')
    print('No system volume or boot snapshot was changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--x299', type=Path, required=True, help='public HAO-X299 checkout')
    parser.add_argument('--output', type=Path, required=True, help='new local work directory')
    parser.add_argument('--profile', choices=('iconservices', 'status'), default='status')
    parser.add_argument('--build', action='store_true', help='build a local overlay from matching 26B131 inputs')
    parser.add_argument('--hao', type=Path, help='pinned HAO Patcher checkout')
    parser.add_argument('--cache', type=Path, help='26B131 OS cryptex System/Library/dyld directory')
    parser.add_argument('--resources', type=Path, help='26B131 RenderBox Versions/A/Resources')
    args = parser.parse_args()
    try:
        stage(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
