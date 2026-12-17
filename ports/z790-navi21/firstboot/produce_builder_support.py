#!/usr/bin/env python3.14
"""Obtain and verify five independent HAO builder-support rows on Tahoe.

Downloads OpenCore and pinned Python archives, assembles the pinned wheel
site, and rebuilds OCLP source. Only exact HAO row hashes are registered.
No image, EFI, snapshot, or physical disk is a target.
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
import urllib.request


HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
DOWNLOAD_ROWS = ("opencore_release", "python_x86_64", "python_arm64")


def fail(message):
    raise SystemExit(message)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def locate(lock, folders, name):
    for folder in folders:
        row = lock["rows"](str(folder)).get(name)
        if row:
            return folder, row[0], Path(row[1])
    fail(f"HAO input row missing: {name}")


def link(lock, folder, name, candidate, expected, destination, hao):
    if not destination.is_relative_to(hao / "store"):
        fail(f"{name} store destination is unexpected")
    actual = lock["row_hash"](str(folder), name, str(candidate))
    if actual != expected:
        fail(f"{name} hash differs: {actual} != {expected}; output kept on HAOBUILD")
    if os.path.lexists(destination):
        if not destination.exists() or lock["row_hash"](str(folder), name, str(destination)) != expected:
            fail(f"{name} store destination already differs: {destination}")
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.symlink_to(candidate.resolve(), target_is_directory=candidate.is_dir())
    problems = lock["check_row"](str(folder), name, str(destination))
    if problems:
        fail(f"{name} HAO check failed: {'; '.join(problems)}")
    print(f"Registered {name}: {actual}", flush=True)


def fetch(name, expected, catalog, downloads, scratch):
    entry = catalog.get(name)
    if not entry or entry.get("class") != "download" or not entry.get("url", "").startswith("https://"):
        fail(f"{name} has no pinned HTTPS download entry")
    local = downloads / entry["name"]
    candidate = local if local.is_file() and sha256(local) == expected else scratch / entry["name"]
    if candidate.is_file():
        if sha256(candidate) != expected:
            fail(f"Existing {name} has the wrong hash: {candidate}")
        print(f"Reused {name}: {expected}", flush=True)
        return candidate
    scratch.mkdir(parents=True, exist_ok=True)
    temporary = scratch / (entry["name"] + f".partial-{os.getpid()}")
    if temporary.exists():
        fail(f"Prior partial download exists: {temporary}")
    try:
        with urllib.request.urlopen(entry["url"], timeout=120) as response, temporary.open("xb") as out:
            if not response.url.startswith("https://"):
                fail(f"{name} redirected outside HTTPS")
            for block in iter(lambda: response.read(8 << 20), b""):
                out.write(block)
        if sha256(temporary) != expected:
            fail(f"Downloaded {name} does not match HAO's SHA-256 pin")
        temporary.replace(candidate)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Downloaded and verified {name}: {expected}", flush=True)
    return candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    args = parser.parse_args()
    work = args.work.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    hao = work / "hao-patcher"
    if platform.machine() != "x86_64" or subprocess.check_output(
            ["sw_vers", "-buildVersion"], text=True).strip() != "25G429":
        fail("Run on dogansan's Intel Tahoe 25G429 host")
    if subprocess.check_output(["git", "-C", str(hao), "rev-parse", "HEAD"],
                               text=True).strip() != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    if not (hao / "pipeline/assemblies/z790-navi21-26B131.json").is_file():
        fail("Z790 source patch is absent")
    if not any(f" on {scratch} (apfs," in line for line in subprocess.check_output(
            ["mount"], text=True).splitlines()):
        fail("Scratch path is not a mounted APFS volume")
    if os.statvfs(scratch).f_bavail * os.statvfs(scratch).f_frsize < 10 * (1 << 30):
        fail("Less than 10 GiB free on the APFS scratch volume")
    inputs = scratch / "z790-hao-inputs"
    if not inputs.is_dir():
        fail("Prior Z790 inputs are missing")
    downloads = work / "downloads"
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    folders = [hao / "pipeline/inputs/golden/26B131", hao / "pipeline/inputs/25G342",
               hao / "pipeline/inputs/common"]
    catalog = json.loads((hao / "pipeline/release-classes.json").read_text())["rows"]
    pins = json.loads((Path(__file__).parent / "canonical-input-hashes.json").read_text())["rows"]
    names = DOWNLOAD_ROWS + tuple(sorted(name for name in catalog if name.startswith("python_site_")))
    errors = []
    for name in names:
        try:
            folder, expected, destination = locate(lock, folders, name)
            if name in pins and expected != pins[name]["sha256"]:
                fail(f"{name} HAO pin differs from public record")
            candidate = fetch(name, expected, catalog, downloads, inputs / "builder-downloads")
            link(lock, folder, name, candidate, expected, destination, hao)
        except (OSError, ValueError, SystemExit) as error:
            print(f"Stopped independent {name}: {error}", file=sys.stderr, flush=True)
            errors.append(name)
    if not any(name.startswith("python_site_") for name in errors):
        try:
            name = "python_site"
            folder, expected, destination = locate(lock, folders, name)
            if expected != pins[name]["sha256"]:
                fail("python_site HAO pin differs from public record")
            artifact = inputs / "python-site-25G342"
            if not artifact.exists():
                subprocess.run([sys.executable, "-I", str(hao / "pipeline/python-site"),
                                "make", str(artifact)], check=True)
            link(lock, folder, name, artifact / "site", expected, destination, hao)
        except (OSError, ValueError, SystemExit, subprocess.CalledProcessError) as error:
            print(f"Stopped independent python_site: {error}", file=sys.stderr, flush=True)
            errors.append("python_site")
    try:
        name = "oclp_source"
        folder, expected, destination = locate(lock, folders, name)
        if expected != pins[name]["sha256"]:
            fail("oclp_source HAO pin differs from public record")
        artifact = inputs / "oclp-source-25G342"
        if not artifact.exists():
            subprocess.run([sys.executable, "-I", str(hao / "tools/asset-build/asset-build"),
                            name, str(artifact)], check=True)
        link(lock, folder, name, artifact / "oclp-source.tar", expected, destination, hao)
    except (OSError, ValueError, SystemExit, subprocess.CalledProcessError) as error:
        print(f"Stopped independent oclp_source: {error}", file=sys.stderr, flush=True)
        errors.append("oclp_source")
    if errors:
        fail("Matching support inputs kept; unresolved: " + ", ".join(errors))
    print("Five core builder-support rows verified; no image, EFI or physical disk was used.")


if __name__ == "__main__":
    main()
