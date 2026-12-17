#!/usr/bin/env python3.14
"""Build and register four independent, pinned HAO helper rows on Tahoe.

This stage writes only under the APFS scratch folder and the local HAO store.
It does not build an image, alter an EFI, or address any physical disk.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import subprocess
import sys


HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
ROWS = (
    "display_state_shim",
    "corewifi_compat",
    "windowserver_filter_shim",
    "corespotlight_compat_shim",
)


def fail(message):
    raise SystemExit(message)


def output(*argv):
    return subprocess.check_output([str(x) for x in argv], text=True).strip()


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    args = parser.parse_args()
    work = args.work.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    hao = work / "hao-patcher"
    if platform.machine() != "x86_64" or output("sw_vers", "-buildVersion") != "25G429":
        fail("Run on dogansan's Intel Tahoe 25G429 host")
    if output("git", "-C", hao, "rev-parse", "HEAD") != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    if not (hao / "pipeline/assemblies/z790-navi21-26B131.json").is_file():
        fail("The Z790 source patch is missing")
    if not any(f" on {scratch} (apfs," in line for line in output("mount").splitlines()):
        fail("Scratch path is not a mounted APFS volume")
    inputs = scratch / "z790-hao-inputs"
    if not inputs.is_dir():
        fail("Previous Z790 input stage is missing")
    pins = json.loads((Path(__file__).parent / "canonical-input-hashes.json").read_text())["rows"]
    variants = json.loads((Path(__file__).parent / "verified-local-variants.json").read_text())["rows"]
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    errors = []
    for name in ROWS:
        spec = pins[name]
        folder = hao / spec["folder"]
        expected, destination = lock["rows"](str(folder))[name]
        if expected not in (spec["sha256"], variants[name]["variant"]):
            fail(f"HAO input pin changed for {name}: {expected}")
        destination = Path(destination)
        if not destination.is_relative_to(hao / "store") or not destination.name.endswith(".dylib"):
            fail(f"Unexpected HAO store destination for {name}: {destination}")
        artifact = inputs / f"hao-helper-{name}-26B131"
        candidate = artifact / destination.name
        try:
            if not artifact.exists():
                subprocess.run([sys.executable, "-I", str(hao / "tools/asset-build/asset-build"),
                                name, str(artifact)], check=True)
            if not candidate.is_file() or candidate.is_symlink():
                fail(f"Produced helper is missing or linked: {candidate}")
            actual = lock["row_hash"](str(folder), name, str(candidate))
            if actual != expected or sha256(candidate) != expected:
                fail(f"{name} hash differs: {actual} != {expected}; no store link added")
            if destination.exists() or destination.is_symlink():
                if not destination.is_symlink() or destination.resolve() != candidate.resolve():
                    fail(f"Existing HAO store path differs; refusing to replace: {destination}")
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.symlink_to(candidate)
            if lock["check_row"](str(folder), name, str(destination)):
                fail(f"HAO row check failed for {name}")
            print(f"Verified and registered {name}: {actual}", flush=True)
        except (SystemExit, subprocess.CalledProcessError) as error:
            print(f"Stopped independent {name}: {error}", file=sys.stderr, flush=True)
            errors.append(name)
    if errors:
        fail("Matching helpers were kept; unresolved rows: " + ", ".join(errors))
    print("Four HAO helper rows verified; no image, EFI or physical disk was used.")


if __name__ == "__main__":
    main()
