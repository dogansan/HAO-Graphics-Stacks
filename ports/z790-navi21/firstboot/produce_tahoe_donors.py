#!/usr/bin/env python3.14
"""Produce and register the pinned 25G342 Tahoe donor inputs on dogansan's Tahoe host.

This is a file-only source build. It reads the local Apple installer, KDK and
already verified 26B131 userspace images, writes products on an APFS scratch
volume, and links only hash-matching products into the local HAO store.
It has no image, EFI, snapshot or physical-disk target.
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
INSTALLER_SHA256 = "3d9551b7a18c1fa2f86e7002a132ec3db34d7915fa842cb1e890480b51be4ef3"
KDK_SHA256 = "219f27c7e039b6ab3426496e0d5852d55a31d00b3d3984d855cba04377c5dba0"
OS_CACHE_SHA256 = "70f759a58b6ada3ebeef6ab40c22a50100a534d01b67439f4feca18fd1098e8b"
CORE_ROWS = (
    "tahoe_kmutil", "tahoe_basesystem", "tahoe_native_donors",
    "tahoe_extensions_donors", "tahoe_driverkit_donors",
    "tahoe_boot_donors", "tahoe_recovery_donors", "tahoe_kc_builder",
)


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


def pinned_file(downloads, pattern, expected, specified=None):
    candidates = [specified.resolve(strict=True)] if specified else sorted(downloads.glob(pattern))
    matching = [path for path in candidates if path.is_file() and sha256(path) == expected]
    if len(matching) != 1:
        fail(f"Expected exactly one SHA-pinned {pattern} in {downloads}; found {len(matching)}")
    print(f"Verified {matching[0].name}: {expected}", flush=True)
    return matching[0]


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def link(destination, source):
    source = source.resolve(strict=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(destination):
        if destination.is_symlink() and destination.resolve() == source:
            return
        fail(f"Existing HAO store path differs; refusing to replace: {destination}")
    destination.symlink_to(source, target_is_directory=source.is_dir())


def checked(lock, folder, name, candidate, pins):
    expected, path = lock["rows"](str(folder))[name]
    if name in pins and expected != pins[name]["sha256"]:
        fail(f"HAO input pin changed for {name}: {expected}")
    if name == "tahoe_os_cache_x86_64h" and expected != OS_CACHE_SHA256:
        fail(f"HAO OS-cache pin changed: {expected}")
    if not candidate.exists():
        fail(f"Produced {name} file is missing: {candidate}")
    actual = lock["row_hash"](str(folder), name, str(candidate))
    if actual != expected:
        fail(f"{name} SHA-256 mismatch: {actual} != {expected}; no store link added")
    problems = lock["check_row"](str(folder), name, str(candidate))
    if problems:
        fail(f"{name} failed HAO checks: {'; '.join(problems)}")
    destination = Path(path)
    if not destination.is_relative_to(Path(lock["TOP"]) / "store"):
        fail(f"Unexpected HAO store destination for {name}: {destination}")
    print(f"Verified {name}: {actual}", flush=True)
    return destination


def ensure_cache_images(hao, userspace, inputs):
    cache_images = inputs / "gg-cache-images-26B131.txt"
    with tempfile.TemporaryDirectory(prefix=".cache-images-", dir=inputs) as temporary:
        fresh = Path(temporary) / "images.txt"
        run(sys.executable, "-I", hao / "pipeline/unpack/cache-images", "dmg",
            userspace / "rosetta.dmg", fresh)
        if cache_images.exists():
            if cache_images.read_bytes() != fresh.read_bytes():
                fail(f"Existing Golden Gate cache-image list differs: {cache_images}")
        else:
            fresh.replace(cache_images)
    return cache_images


def ensure_ripatch(hao, inputs):
    artifact = inputs / "ripatch-25G342"
    program = artifact / "ripatch"
    if artifact.exists():
        try:
            record = json.loads((artifact / "build.json").read_text())
        except (OSError, ValueError) as error:
            fail(f"Existing ripatch product lacks a valid record: {error}")
        if not program.is_file() or record.get("files", {}).get("ripatch") != sha256(program):
            fail("Existing ripatch product differs from its producer record")
    else:
        run(sys.executable, "-I", hao / "pipeline/unpack/build-tools", "ripatch", artifact)
    return program


def ensure_donor_extraction(hao, inputs, userspace, installer, kdk, cache_images, ripatch):
    donor = inputs / "donor-inputs-25G342-26B131"
    if not donor.exists():
        mountpoint = Path(tempfile.mkdtemp(prefix=".gg-system-", dir=inputs))
        mounted = False
        try:
            run("hdiutil", "attach", "-readonly", "-nobrowse", "-owners", "on",
                "-mountpoint", mountpoint, userspace / "filesystem.dmg")
            mounted = True
            run(sys.executable, "-I", hao / "pipeline/unpack/donor-inputs", installer, donor,
                "--requirements", hao / "tools/tahoe-donors/recipes/intel-donors.json",
                "--kdk", kdk, "--ripatch", ripatch,
                "--target-system", mountpoint, "--target-cache-images", cache_images)
        finally:
            if mounted:
                run("hdiutil", "detach", mountpoint)
            mountpoint.rmdir()
    try:
        record = json.loads((donor / "report.json").read_text())
        recipe = json.loads((donor / "recipe.json").read_text())
    except (OSError, ValueError) as error:
        fail(f"Donor extraction is absent or incomplete; preserve it for review: {error}")
    if record.get("build") != "25G342" or recipe.get("origin", {}).get("installer_sha256") != INSTALLER_SHA256:
        fail("Donor extraction does not match the pinned 25G342 installer")
    if (record.get("kdk") or {}).get("sha256") != KDK_SHA256:
        fail("Donor extraction does not match the pinned 25G342 KDK")
    missing = [item for item in record.get("report", [])
               if item.get("required") and item.get("status") != "found"]
    if missing:
        fail(f"Donor extraction reports {len(missing)} missing required items; inspect report.txt")
    print(f"Verified 25G342 donor extraction: {donor}", flush=True)
    return donor


def ensure_role(hao, inputs, donor, role, lock, folder, pins):
    name = f"tahoe_{role}_donors"
    result = inputs / f"tahoe-{role}-25G342-26B131"
    tree = donor / "tree"
    recipe = donor / "recipe.json"
    metadata = donor / "lists/sys.tsv"
    links = donor / "zip/AssetData/payloadv2/links.txt"
    args = [sys.executable, "-I", hao / "tools/tahoe-donors/make", role,
            "--recipe", recipe, "--output", result]
    if role in ("native", "extensions"):
        args += ["--tree", tree, "--metadata", metadata, "--links", links]
        if role == "native":
            args += ["--cache", donor / "out/os-cache"]
    elif role == "driverkit":
        args += ["--source", donor / "out/driverkit", "--metadata",
                 donor / "out/driverkit/metadata.tsv"]
    else:
        args += ["--tree", tree, "--unpack", donor,
                 "--map", donor / "preboot-recovery-map.tsv"]
    if not result.exists():
        run(*args)
    destination = checked(lock, folder, name, result, pins)
    link(destination, result)
    lock["path"](str(folder), name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    parser.add_argument("--installer", type=Path,
                        help="25G342 InstallAssistant.pkg if not directly under downloads")
    parser.add_argument("--kdk", type=Path,
                        help="25G342 Kernel Debug Kit DMG if not directly under downloads")
    args = parser.parse_args()
    work = args.work.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    hao = work / "hao-patcher"
    if platform.machine() != "x86_64" or output("sw_vers", "-buildVersion") != "25G429":
        fail("Run on the reported Intel Tahoe 25G429 host")
    if output("git", "-C", str(hao), "rev-parse", "HEAD") != PINNED_COMMIT:
        fail("HAO source is not at the pinned commit")
    if not (hao / "pipeline/assemblies/z790-navi21-26B131.json").is_file():
        fail("Z790 source patch is missing")
    if not any(f" on {scratch} (apfs," in line for line in output("mount").splitlines()):
        fail("Scratch path is not a mounted APFS volume")
    inputs = scratch / "z790-hao-inputs"
    if not inputs.is_dir():
        fail("Golden Gate input folder is missing; complete the previous step first")
    new_extraction = not (inputs / "donor-inputs-25G342-26B131").exists()
    free_gib = os.statvfs(scratch).f_bavail * os.statvfs(scratch).f_frsize / (1 << 30)
    required_gib = 80 if new_extraction else 20
    if free_gib < required_gib:
        fail(f"Only {free_gib:.1f} GiB free on APFS scratch; need {required_gib} GiB for this stage")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    golden = hao / "pipeline/inputs/golden/26B131"
    tahoe = hao / "pipeline/inputs/25G342"
    pins = json.loads((Path(__file__).parent / "canonical-input-hashes.json").read_text())["rows"]
    variants = json.loads((Path(__file__).parent / "verified-local-variants.json").read_text())["rows"]
    boot_pin = lock["rows"](str(golden))["tahoe_boot_donors"][0]
    if boot_pin == variants["tahoe_boot_donors"]["variant"]:
        pins["tahoe_boot_donors"] = dict(pins["tahoe_boot_donors"], sha256=boot_pin)
    for name in CORE_ROWS:
        folder = tahoe if name in ("tahoe_kmutil", "tahoe_basesystem", "tahoe_kc_builder") else golden
        if lock["rows"](str(folder))[name][0] != pins[name]["sha256"]:
            fail(f"HAO row pin differs from the public Z790 manifest: {name}")
    userspace = inputs / "golden-gate-userspace-26B131/payload"
    if lock["path"](str(golden), "golden_gate_userspace") != str(hao /
            "store/artifacts/golden-gate-userspace-26B131-20261111-233e85a09887/payload"):
        fail("Registered Golden Gate userspace row has an unexpected destination")
    downloads = work / "downloads"
    installer = pinned_file(downloads, "InstallAssistant.pkg", INSTALLER_SHA256, args.installer)
    kdk = pinned_file(downloads, "Kernel_Debug_Kit_26.7.3_build_25G342.dmg", KDK_SHA256, args.kdk)
    cache_images = ensure_cache_images(hao, userspace, inputs)
    ripatch = ensure_ripatch(hao, inputs)
    donor = ensure_donor_extraction(hao, inputs, userspace, installer, kdk, cache_images, ripatch)

    kmutil = donor / "tree/usr/bin/kmutil"
    kmutil_dest = checked(lock, tahoe, "tahoe_kmutil", kmutil, pins)
    link(kmutil_dest.parents[3], donor)
    lock["path"](str(tahoe), "tahoe_kmutil")
    base = donor / "out/BaseSystem-x86_64.dmg"
    base_dest = checked(lock, tahoe, "tahoe_basesystem", base, pins)
    link(base_dest, base)
    lock["path"](str(tahoe), "tahoe_basesystem")
    os_cache = donor / "out/os-cache/dyld_shared_cache_x86_64h"
    cache_dest = checked(lock, tahoe, "tahoe_os_cache_x86_64h", os_cache, pins)
    link(cache_dest.parent, os_cache.parent)
    lock["path"](str(tahoe), "tahoe_os_cache_x86_64h")

    independent_errors = []
    for role in ("native", "extensions", "driverkit", "boot", "recovery"):
        try:
            ensure_role(hao, inputs, donor, role, lock, golden, pins)
        except (SystemExit, subprocess.CalledProcessError) as error:
            print(f"Stopped independent {role} role: {error}", file=sys.stderr, flush=True)
            independent_errors.append(role)
    builder = inputs / "tahoe-kc-builder-25G342"
    try:
        if not builder.exists():
            run(sys.executable, "-I", hao / "pipeline/unpack/kc-builder", builder,
                "--inputs", tahoe)
        builder_file = builder / "libKernelCollectionBuilder.dylib"
        builder_dest = checked(lock, tahoe, "tahoe_kc_builder", builder_file, pins)
        link(builder_dest.parent, builder)
        lock["path"](str(tahoe), "tahoe_kc_builder")
    except (SystemExit, subprocess.CalledProcessError) as error:
        print(f"Stopped independent Tahoe collection builder: {error}",
              file=sys.stderr, flush=True)
        independent_errors.append("tahoe_kc_builder")
    if independent_errors:
        fail("Verified matching inputs were kept; independent rows still need review: "
             + ", ".join(independent_errors))
    print("Eight core Tahoe input rows plus the OS cache verified; ADATA was not used.")


if __name__ == "__main__":
    main()
