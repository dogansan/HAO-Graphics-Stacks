#!/bin/sh
# First, file-only Z790 HAO input producer on dogansan's Tahoe host.
set -eu

work=${Z790_WORK:-"$HOME/z790-hao-work"}
scratch=${Z790_SCRATCH:-/Volumes/Eros}
ipsw="$work/downloads/UniversalMac_27.2.1_26B131_Restore.ipsw"
hao="$work/hao-patcher"
out="$scratch/z790-hao-inputs/golden-gate-userspace-26B131"
expected=233e85a09887579d47d0b195e7db72be7f204261059c6946f719acf6b300814f
commit=b3367205d7244fb4289a186cb487fea3f3a40235
tool_dir="$hao/store/inputs/ipsw-tool-3.1.737"
tool="$tool_dir/ipsw_3.1.737_macOS_universal.tar.gz"
tool_hash=a871dfbd55fef19dd433bb46964460c97fa9eeb4ee7ec8c5c29934209dc79c6e
tool_url=https://github.com/blacktop/ipsw/releases/download/v3.1.737/ipsw_3.1.737_macOS_universal.tar.gz

[ "$(uname -m)" = x86_64 ] || { echo 'Intel Tahoe host required' >&2; exit 2; }
[ "$(sw_vers -buildVersion)" = 25G429 ] || { echo 'Expected the reported Tahoe 25G429 host' >&2; exit 2; }
[ -f "$ipsw" ] || { echo "Missing IPSW: $ipsw" >&2; exit 2; }
[ -d "$hao/.git" ] || { echo "Missing HAO checkout: $hao" >&2; exit 2; }
[ "$(git -C "$hao" rev-parse HEAD)" = "$commit" ] || { echo 'HAO source is not at the pinned commit' >&2; exit 2; }
[ -f "$hao/pipeline/assemblies/z790-navi21-26B131.json" ] || { echo 'Z790 source patch is missing' >&2; exit 2; }
[ -d "$scratch" ] && mount | grep -F " on $scratch (apfs," >/dev/null || { echo "APFS scratch volume missing: $scratch" >&2; exit 2; }
actual=$(shasum -a 256 "$ipsw" | awk '{print $1}')
[ "$actual" = "$expected" ] || { echo "IPSW SHA-256 mismatch: $actual" >&2; exit 2; }

# Keep the host's newer /usr/local/bin/ipsw untouched. HAO accepts its pinned
# archive through --ipsw-tool and checks the extracted executable's version.
mkdir -p "$tool_dir"
if [ ! -e "$tool" ]; then
    temp=$(mktemp "$tool_dir/.ipsw-download.XXXXXX")
    trap 'rm -f "$temp"' EXIT HUP INT TERM
    /usr/bin/curl --fail --location --retry 3 --output "$temp" "$tool_url"
    downloaded=$(shasum -a 256 "$temp" | awk '{print $1}')
    [ "$downloaded" = "$tool_hash" ] || { echo "Pinned ipsw archive SHA-256 mismatch: $downloaded" >&2; exit 2; }
    mv "$temp" "$tool"
    trap - EXIT HUP INT TERM
fi
found=$(shasum -a 256 "$tool" | awk '{print $1}')
[ "$found" = "$tool_hash" ] || { echo "Pinned ipsw archive SHA-256 mismatch: $found" >&2; exit 2; }

# The earlier version-check stop left exactly two empty producer directories.
# rmdir refuses any file, nonempty directory, symlink, or unrecognized content.
if [ -e "$out" ]; then
    [ -d "$out" ] && [ ! -L "$out" ] && [ ! -e "$out/build.json" ] || { echo "Output contains producer data; refusing to remove: $out" >&2; exit 2; }
    python3 - "$out" <<'PY' || { echo "Output is not the expected empty version-check residue: $out" >&2; exit 2; }
from pathlib import Path
import sys
root = Path(sys.argv[1])
children = list(root.iterdir())
assert {item.name for item in children} == {'payload', 'sources'}
assert all(item.is_dir() and not item.is_symlink() and not any(item.iterdir()) for item in children)
PY
    rmdir "$out/payload" "$out/sources" "$out" || { echo "Output is not the expected empty version-check residue: $out" >&2; exit 2; }
fi
df -h "$scratch"
mkdir -p "$scratch/z790-hao-inputs"
echo "Verified 26B131 IPSW and pinned ipsw 3.1.737 archive; producing userspace images in $out"
cd "$hao"
python3.14 -I patches/golden-gate-userspace/build/make \
  --ipsw "$ipsw" --board j293ap --ipsw-tool "$tool" --out "$out"
python3 - "$out/build.json" "$expected" <<'PY'
import json, sys
with open(sys.argv[1]) as stream:
    record = json.load(stream)
if record.get('status') != 'complete' or record.get('ipsw_sha256') != sys.argv[2] or record.get('build') != '26B131':
    raise SystemExit('Producer record does not confirm the pinned 26B131 IPSW')
print('First source input complete; ADATA was not used.')
PY
