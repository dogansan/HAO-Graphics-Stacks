#!/bin/sh
# File-backed Z790 HAO image build; deliberately has no physical-disk option.
set -eu
[ "$#" -eq 4 ] || { echo "usage: $0 STAGED_KIT GOLDEN_RUN_RECORD HAO_CHECKOUT EMPTY_OUTPUT_DIRECTORY" >&2; exit 2; }
kit=$1
record=$2
hao=$3
out=$4
case "$kit" in /*) ;; *) echo "Kit path must be absolute" >&2; exit 2 ;; esac
case "$record" in /*) ;; *) echo "Record path must be absolute" >&2; exit 2 ;; esac
case "$hao" in /*) ;; *) echo "HAO checkout path must be absolute" >&2; exit 2 ;; esac
[ "$(id -u)" -eq 0 ] || { echo "Run via sudo on an Intel Tahoe system" >&2; exit 2; }
[ "$(uname -m)" = x86_64 ] || { echo "An Intel Tahoe host is required" >&2; exit 2; }
case "$(sw_vers -buildVersion)" in
    25G342|25G429) ;;
    *) echo "Unchecked Tahoe host build; refusing" >&2; exit 2 ;;
esac
[ -f "$kit/kit.json" ] || { echo "Staged kit.json missing" >&2; exit 2; }
[ -x "$kit/py-x86_64/bin/python3.12" ] || { echo "Staged Intel Python missing" >&2; exit 2; }
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
"$kit/py-x86_64/bin/python3.12" -I "$script_dir/check_z790_kit.py" "$kit" "$record" "$hao" || exit $?
case "$out" in /*) ;; *) echo "Output must be an absolute path" >&2; exit 2 ;; esac
[ ! -e "$out" ] || { echo "Output exists; refusing to overwrite" >&2; exit 2; }
parent=${out%/*}
[ -d "$parent" ] || { echo "Output parent missing" >&2; exit 2; }
free_kib=$(df -kP "$parent" | awk 'NR==2 {print $4}')
# This is free space for temporary image assembly on the Tahoe build host.
# It is not the 100 GiB target image size or the ADATA SSD capacity.
[ "$free_kib" -ge 230686720 ] || { echo "Build-folder free space is below this experimental launcher's conservative 220 GiB guard; the target image is 100 GiB. No disk was touched." >&2; exit 2; }
mkdir "$out"
umask 077
printf 'Build log: %s/build.log\n' "$out"
printf 'This run creates a regular image file only; it has no --disk argument.\n'
(
    cd "$out"
    sw_vers
    uname -a
    "$kit/py-x86_64/bin/python3.12" -I -B - "$kit/kit.json" <<'PY'
import hashlib, sys
with open(sys.argv[1], 'rb') as stream:
    print('kit.json SHA-256:', hashlib.file_digest(stream, 'sha256').hexdigest())
PY
    status=0
    /bin/sh "$kit/assembly-source/golden-assemble.sh" "$kit" "$out/assembly" --no-cryptex-cache || status=$?
    printf '%s\n' "$status" > "$out/build.exit"
    exit "$status"
) > "$out/build.log" 2>&1
