#!/usr/bin/env python3.14
"""Verify the first 26B131 producer and register its userspace and Intel kernel rows.

Runs on dogansan's Intel Tahoe 25G429 host. Reads the completed IPSW producer
output, mounts its System image read-only to package the kernel, and adds only
two symlinks under the local HAO store. It has no physical-disk target.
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
import tempfile


PINNED_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
IPSW_SHA256 = "233e85a09887579d47d0b195e7db72be7f204261059c6946f719acf6b300814f"


def fail(message):
    raise SystemExit(message)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def checked_row(lock, folder, name, candidate):
    expected, destination = lock["rows"](str(folder))[name]
    actual = lock["row_hash"](str(folder), name, str(candidate))
    if actual != expected:
        fail(f"{name} SHA-256 mismatch: {actual} != {expected}; no store link added")
    problems = lock["check_row"](str(folder), name, str(candidate))
    if problems:
        fail(f"{name} failed HAO checks: {'; '.join(problems)}")
    return Path(destination), actual


def link_artifact(destination, source):
    source = source.resolve(strict=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(destination):
        if destination.is_symlink() and destination.resolve() == source:
            return
        fail(f"Store artifact already exists; refusing to replace: {destination}")
    destination.symlink_to(source, target_is_directory=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hao", type=Path,
                        default=Path.home() / "z790-hao-work/hao-patcher")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/Eros")))
    args = parser.parse_args()
    hao = args.hao.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    if platform.machine() != "x86_64" or output("sw_vers", "-buildVersion") != "25G429":
        fail("Run on the reported Intel Tahoe 25G429 host")
    if output("git", "-C", str(hao), "rev-parse", "HEAD") != PINNED_COMMIT:
        fail("HAO source is not at the pinned commit")
    if not (hao / "pipeline/assemblies/z790-navi21-26B131.json").is_file():
        fail("Z790 source patch is missing")
    if not any(f" on {scratch} (apfs," in line for line in output("mount").splitlines()):
        fail("Scratch path is not a mounted APFS volume")

    inputs = scratch / "z790-hao-inputs"
    userspace = inputs / "golden-gate-userspace-26B131"
    payload = userspace / "payload"
    try:
        record = json.loads((userspace / "build.json").read_text())
    except (OSError, ValueError) as error:
        fail(f"Missing or invalid completed userspace producer record: {error}")
    if (record.get("status"), record.get("build"), record.get("board"),
            record.get("ipsw_sha256")) != ("complete", "26B131", "j293ap", IPSW_SHA256):
        fail("Userspace producer record does not match the pinned 26B131 IPSW")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    folder = hao / "pipeline/inputs/golden/26B131"
    userspace_row, userspace_hash = checked_row(lock, folder, "golden_gate_userspace", payload)
    if userspace_row.name != "payload":
        fail("Unexpected userspace row layout")

    kernel_row = Path(lock["rows"](str(folder))["darwin27_kernel"][1])
    if kernel_row.name != "kernel" or kernel_row.parent.name != "payload":
        fail("Unexpected kernel row layout")
    kernel_artifact = inputs / "kernel-foundation-26B131"
    kernel_payload = kernel_artifact / "payload/kernel"
    mounted = False
    mountpoint = Path(tempfile.mkdtemp(prefix=".z790-gg-system-", dir=inputs))
    try:
        image = payload / "filesystem.dmg"
        if not image.is_file():
            fail("Golden Gate filesystem image is missing")
        subprocess.run(["hdiutil", "attach", "-readonly", "-nobrowse", "-owners", "on",
                        "-mountpoint", str(mountpoint), str(image)], check=True,
                       stdout=subprocess.DEVNULL)
        mounted = True
        source_kernel = mountpoint / "System/Library/Kernels/kernel"
        if not source_kernel.is_file():
            fail("Intel kernel is missing from the read-only System image")
        expected_kernel = lock["rows"](str(folder))["darwin27_kernel"][0]
        actual_kernel = sha256(source_kernel)
        if actual_kernel != expected_kernel:
            fail(f"Intel kernel SHA-256 mismatch: {actual_kernel} != {expected_kernel}")
        if not kernel_artifact.exists():
            subprocess.run([sys.executable, "-I", str(hao / "tools/kernel-foundation/make"),
                            "kernel", "--kernel", str(source_kernel), "--out", str(kernel_artifact)],
                           check=True)
    finally:
        if mounted:
            subprocess.run(["hdiutil", "detach", str(mountpoint)], check=True,
                           stdout=subprocess.DEVNULL)
        mountpoint.rmdir()

    if not (kernel_artifact / "build.json").is_file():
        fail("Kernel package has no producer record")
    kernel_row, kernel_hash = checked_row(lock, folder, "darwin27_kernel", kernel_payload)
    for destination, source in ((userspace_row.parent, userspace),
                                (kernel_row.parent.parent, kernel_artifact)):
        if os.path.lexists(destination) and not (
                destination.is_symlink() and destination.resolve() == source.resolve()):
            fail(f"Store artifact already exists; refusing to replace: {destination}")
    link_artifact(userspace_row.parent, userspace)
    link_artifact(kernel_row.parent.parent, kernel_artifact)
    for name in ("golden_gate_userspace", "darwin27_kernel"):
        lock["path"](str(folder), name)
    print(f"Registered golden_gate_userspace {userspace_hash}")
    print(f"Registered darwin27_kernel {kernel_hash}")
    print("Two HAO input rows verified; no physical disk was used.")


if __name__ == "__main__":
    main()
