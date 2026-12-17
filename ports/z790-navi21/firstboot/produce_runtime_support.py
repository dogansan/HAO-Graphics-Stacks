#!/usr/bin/env python3.14
"""Produce collection-independent HAO inputs on Tahoe.

This builds codeid_carrier from pinned hao-runtime source. Given the exact
official archive, it also completes hao_runtime from Apple images already
registered in the HAO store. It has no image, EFI, snapshot or disk target.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import shutil
import subprocess
import sys


HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
CODEID_SOURCE_COMMIT = "33a0a0404d3f5c3008c79e295026ea99bee563eb"
CODEID_SOURCE_URL = "https://github.com/lythka/hao-runtime.git"


def fail(message):
    raise RuntimeError(message)


def output(*argv):
    return subprocess.check_output([str(x) for x in argv], text=True).strip()


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def row(hao, lock, name):
    for folder in (hao / "pipeline/inputs/golden/26B131",
                   hao / "pipeline/inputs/25G342", hao / "pipeline/inputs/common"):
        spec = lock["rows"](str(folder)).get(name)
        if spec:
            expected, destination = spec
            destination = Path(destination)
            if not destination.is_relative_to(hao / "store"):
                fail(f"Unexpected destination for {name}: {destination}")
            return folder, expected, destination
    fail(f"Missing HAO row: {name}")


def checked(hao, lock, name):
    folder, expected, destination = row(hao, lock, name)
    if not destination.exists():
        return False
    if lock["row_hash"](str(folder), name, str(destination)) != expected:
        fail(f"Existing {name} has a different hash; refusing to replace it")
    if lock["check_row"](str(folder), name, str(destination)):
        fail(f"Existing {name} fails HAO's row check")
    return True


def codeid(hao, scratch, lock):
    name = "codeid_carrier"
    if checked(hao, lock, name):
        print(f"Already verified {name}", flush=True)
        return
    folder, expected, destination = row(hao, lock, name)
    source = scratch / "hao-runtime-codeid-source"
    if not source.exists():
        subprocess.run(["git", "clone", "--no-checkout", CODEID_SOURCE_URL, str(source)], check=True)
        subprocess.run(["git", "-C", str(source), "checkout", "--detach", CODEID_SOURCE_COMMIT], check=True)
    if output("git", "-C", source, "rev-parse", "HEAD") != CODEID_SOURCE_COMMIT:
        fail("The hao-runtime code-identity source has the wrong commit")
    if output("git", "-C", source, "status", "--porcelain"):
        fail("The hao-runtime code-identity source has local changes")
    artifact = scratch / "hao-codeid-carrier-26B131"
    if not artifact.exists():
        subprocess.run([sys.executable, "-I", str(hao / "tools/asset-build/asset-build"),
                        name, str(artifact), "--hao-runtime", str(source)], check=True)
    if lock["row_hash"](str(folder), name, str(artifact)) != expected:
        fail(f"{name} output differs from HAO's pin; kept at {artifact}")
    if destination.exists() or destination.is_symlink():
        fail(f"{name} store destination already exists and was not verified")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.symlink_to(artifact.resolve(), target_is_directory=True)
    if not checked(hao, lock, name):
        fail(f"{name} registration failed")
    print(f"Registered {name}: {expected}", flush=True)


def runtime(hao, scratch, lock, supplied_archive):
    name = "hao_runtime"
    if checked(hao, lock, name):
        print(f"Already verified {name}", flush=True)
        return
    folder, expected, destination = row(hao, lock, name)
    classes = json.loads((hao / "pipeline/release-classes.json").read_text())["rows"]
    spec = classes[name]
    archive_hash = spec["source_sha256"]
    if not supplied_archive.is_file() or supplied_archive.is_symlink():
        fail("The supplied runtime archive is not a regular file")
    if sha256(supplied_archive) != archive_hash:
        fail("The supplied runtime archive does not match HAO's pinned source hash")
    cache = scratch / "hao-runtime-release-cache" / "sha256"
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / archive_hash
    if archive.exists():
        if not archive.is_file() or archive.is_symlink() or sha256(archive) != archive_hash:
            fail("Existing runtime archive in scratch has the wrong hash")
    else:
        temporary = cache / (archive_hash + f".partial-{os.getpid()}")
        try:
            with supplied_archive.open("rb") as source, temporary.open("xb") as out:
                shutil.copyfileobj(source, out, 8 << 20)
            if sha256(temporary) != archive_hash:
                fail("Runtime archive does not match HAO's source hash")
            temporary.replace(archive)
        finally:
            temporary.unlink(missing_ok=True)
    release = scratch / "z790-hao-runtime-only-release.json"
    manifest = {
        "assembly": "dev-z790-bootstrap",
        "assets": [{"row": name, "sha256": archive_hash, "size": archive.stat().st_size,
                    "completed_on_mac": spec["made_on_mac_files"]}],
    }
    if release.exists() and json.loads(release.read_text()) != manifest:
        fail("Existing runtime-only release manifest differs")
    if not release.exists():
        release.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    subprocess.run([sys.executable, "-I", str(hao / "pipeline/place"), str(release),
                    str(cache.parent)], check=True)
    subprocess.run([sys.executable, "-I", str(hao / "pipeline/make-on-mac"), str(release),
                    "--only", name, "--work", str(scratch / "hao-runtime-completion-work"),
                    "--cache", str(cache.parent)], check=True)
    if not checked(hao, lock, name):
        fail(f"{name} is still incomplete; output kept at {destination.parent}")
    print(f"Registered {name}: {expected}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    parser.add_argument("--runtime-archive", type=Path,
                        help="optional official HAO public runtime archive with its exact pinned SHA-256")
    args = parser.parse_args()
    work = args.work.resolve(strict=True)
    scratch_volume = args.scratch.resolve(strict=True)
    if platform.machine() != "x86_64" or output("sw_vers", "-buildVersion") != "25G429":
        fail("Run only on dogansan's Intel Tahoe 25G429 host")
    if not any(f" on {scratch_volume} (apfs," in line for line in output("mount").splitlines()):
        fail("Scratch path is not a mounted APFS volume")
    if os.statvfs(scratch_volume).f_bavail * os.statvfs(scratch_volume).f_frsize < 20 * (1 << 30):
        fail("Less than 20 GiB free on the APFS scratch volume")
    scratch = scratch_volume / "z790-hao-inputs"
    if not scratch.is_dir():
        fail("Prior Z790 inputs are missing")
    hao = work / "hao-patcher"
    if output("git", "-C", hao, "rev-parse", "HEAD") != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    if not (hao / "pipeline/assemblies/dev-z790-bootstrap.json").is_file():
        fail("Z790 source patch is absent")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    pins = json.loads((Path(__file__).parent / "canonical-input-hashes.json").read_text())["rows"]
    for name in ("codeid_carrier", "hao_runtime"):
        if row(hao, lock, name)[1] != pins[name]["sha256"]:
            fail(f"{name} HAO pin differs from the public record")
    errors = []
    try:
        codeid(hao, scratch, lock)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Stopped independent codeid_carrier: {error}", file=sys.stderr, flush=True)
        errors.append("codeid_carrier")
    if args.runtime_archive:
        try:
            runtime(hao, scratch, lock, args.runtime_archive.resolve(strict=True))
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            print(f"Stopped independent hao_runtime: {error}", file=sys.stderr, flush=True)
            errors.append("hao_runtime")
    else:
        print("hao_runtime skipped: the pinned public archive URL currently returns HTTP 404; "
              "no substitute runtime is accepted", flush=True)
    if errors:
        fail("Unresolved runtime-support rows: " + ", ".join(errors))
    print("Requested support rows verified; no image, EFI or physical disk was used.")


if __name__ == "__main__":
    main()
