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

[ "$(uname -m)" = x86_64 ] || { echo 'Intel Tahoe host required' >&2; exit 2; }
[ "$(sw_vers -buildVersion)" = 25G429 ] || { echo 'Expected the reported Tahoe 25G429 host' >&2; exit 2; }
[ -f "$ipsw" ] || { echo "Missing IPSW: $ipsw" >&2; exit 2; }
[ -d "$hao/.git" ] || { echo "Missing HAO checkout: $hao" >&2; exit 2; }
[ "$(git -C "$hao" rev-parse HEAD)" = "$commit" ] || { echo 'HAO source is not at the pinned commit' >&2; exit 2; }
[ -f "$hao/pipeline/assemblies/z790-navi21-26B131.json" ] || { echo 'Z790 source patch is missing' >&2; exit 2; }
[ -d "$scratch" ] && mount | grep -F " on $scratch (apfs," >/dev/null || { echo "APFS scratch volume missing: $scratch" >&2; exit 2; }
[ ! -e "$out" ] || { echo "Output exists; refusing to overwrite: $out" >&2; exit 2; }
actual=$(shasum -a 256 "$ipsw" | awk '{print $1}')
[ "$actual" = "$expected" ] || { echo "IPSW SHA-256 mismatch: $actual" >&2; exit 2; }
df -h "$scratch"
mkdir -p "$scratch/z790-hao-inputs"
echo "Verified 26B131 IPSW; producing userspace images in $out"
cd "$hao"
python3.14 -I patches/golden-gate-userspace/build/make \
  --ipsw "$ipsw" --board j293ap --out "$out"
python3 - "$out/build.json" "$expected" <<'PY'
import json, sys
with open(sys.argv[1]) as stream:
    record = json.load(stream)
if record.get('status') != 'complete' or record.get('ipsw_sha256') != sys.argv[2] or record.get('build') != '26B131':
    raise SystemExit('Producer record does not confirm the pinned 26B131 IPSW')
print('First source input complete; ADATA was not used.')
PY
