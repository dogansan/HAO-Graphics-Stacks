#!/usr/bin/env python3.14
"""Build the nonbootable Z790 bootstrap image and record its actual BootKC.

This is a file-backed producer for the three still-missing kernel repair inputs.
It does not accept a disk target, alter an EFI partition, or deploy an image.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import runpy
import subprocess
import sys


HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
MISSING = {"kernel_repair_efi", "kernel_repair_binding", "intel_commpage_abi"}
EXPECTED_SET = ["darwin27-kernel", "golden-gate-userspace"]
GIB = 1 << 30


def fail(message):
    raise SystemExit(message)


def command(*argv):
    return subprocess.check_output([str(x) for x in argv], text=True).strip()


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def mounted_apfs(path):
    return any(f" on {path} (apfs," in line for line in command("mount").splitlines())


def free_gib(path):
    stat = os.statvfs(path)
    return stat.f_bavail * stat.f_frsize / GIB


def published_diff(source, relative):
    patch = (source / "ports/z790-navi21/hao-source-26b131.patch").read_bytes()
    marker = f"diff --git a/{relative} b/{relative}\n".encode()
    if patch.count(marker) != 1:
        fail(f"Public Z790 patch must contain exactly one change for {relative}")
    start = patch.index(marker)
    end = patch.find(b"\ndiff --git ", start + len(marker))
    if end < 0:
        end = len(patch)
    else:
        end += 1
    return patch[start:end]


def run_logged(argv, logfile, env=None):
    print("Running:", " ".join(str(x) for x in argv), flush=True)
    print("Log:", logfile, flush=True)
    with logfile.open("x") as output:
        result = subprocess.run([str(x) for x in argv], stdout=output,
                                stderr=subprocess.STDOUT, env=env)
    if result.returncode:
        tail = logfile.read_text(errors="replace").splitlines()[-35:]
        print("\n".join(tail), file=sys.stderr)
        fail(f"Stopped with exit {result.returncode}; full log preserved at {logfile}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--build-volume", type=Path,
                        default=Path(os.environ.get("Z790_BUILD_VOLUME", "/Volumes/HAOIMG")))
    parser.add_argument("--inputs-volume", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    parser.add_argument("--attempt", default="", help="optional safe suffix for a fresh build folder")
    args = parser.parse_args()
    if args.attempt and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", args.attempt):
        fail("Attempt must be 1-32 lowercase letters, digits or hyphens")
    if platform.machine() != "x86_64" or command("sw_vers", "-buildVersion") != "25G429":
        fail("Run on dogansan's Intel Tahoe 25G429 host")
    if os.geteuid() == 0:
        fail("Start as the regular Tahoe user; only the image assembly asks for sudo")
    work = args.work.resolve(strict=True)
    hao = (work / "hao-patcher").resolve(strict=True)
    source = (work / "HAO-Graphics-Stacks").resolve(strict=True)
    build_volume = args.build_volume.resolve(strict=True)
    inputs_volume = args.inputs_volume.resolve(strict=True)
    if command("git", "-C", hao, "rev-parse", "HEAD") != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    if not mounted_apfs(build_volume) or not mounted_apfs(inputs_volume):
        fail("Build and input paths must each name a mounted APFS volume root")
    if build_volume == Path("/") or build_volume == inputs_volume:
        fail("Build volume must be separate from the Tahoe and HAO input volumes")
    if free_gib(build_volume) < 240:
        fail(f"Build volume has {free_gib(build_volume):.1f} GiB free; 240 GiB required for this file-only bootstrap")
    if free_gib(inputs_volume) < 15 or free_gib(hao / "store") < 20:
        fail("Less than 15 GiB free on the HAO inputs volume or 20 GiB on the HAO store volume")
    recipe_path = hao / "pipeline/assemblies/dev-z790-bootstrap.json"
    recipe = json.loads(recipe_path.read_text())
    if (recipe.get("target"), recipe.get("golden_build"), recipe.get("donor_build"),
            recipe.get("patch_set"), recipe.get("size_bytes")) != (
            "z790_navi21", "26B131", "25G342", "dev-z790-bootstrap", 100 * GIB):
        fail("Z790 bootstrap recipe differs from the published 100 GiB, nonbootable plan")
    target = json.loads((hao / "pipeline/targets/z790_navi21.json").read_text())
    if (target.get("model") != "MacPro7,1" or "6800 XT" not in target.get("gpu", "")
            or target.get("efi_build", {}).get("row") != "z790_navi21_reference_efi"):
        fail("Z790 target identity differs from the public first-boot profile")
    patch_set = (hao / "pipeline/sets/dev-z790-bootstrap.txt").read_text().splitlines()
    if [line for line in patch_set if line and not line.startswith("#")] != EXPECTED_SET:
        fail("Bootstrap patch set changed; refusing an unknown assembly")
    for relative in ("pipeline/golden-run", "patches/golden-gate-userspace/src/cryptex.py"):
        actual_diff = subprocess.check_output([
            "git", "-c", "diff.mnemonicPrefix=false", "-c", "diff.noprefix=false",
            "-C", str(hao), "diff", "--no-ext-diff", "--no-textconv",
            "--no-color", "--binary", "--unified=3", "--abbrev=7", "--src-prefix=a/",
            "--dst-prefix=b/", "HEAD", "--", relative])
        if actual_diff != published_diff(source, relative):
            fail(f"{relative} differs from the published Z790 source patch")
    relative = "pipeline/stages/golden-assemble.sh"
    tracked = subprocess.check_output(["git", "-C", str(hao), "show", f"HEAD:{relative}"])
    if (hao / relative).read_bytes() != tracked:
        fail("HAO assembler differs from its pinned source")
    # The source-built variants are independently checked by the HAO lock, not
    # relabelled as canonical release assets. The three repair rows must be absent.
    checker = runpy.run_path(str(source / "ports/z790-navi21/firstboot/check_z790_input_rows.py"))
    declared = (set(recipe["inputs"].values()) |
                {"kdk", "fl", "psp_2.0.5", "python_arm64", "python_x86_64",
                 "python_site", "opencore_release", "z790_navi21_reference_efi"})
    for patch in EXPECTED_SET:
        declared.update(json.loads((hao / "patches" / patch / "patch.json").read_text())["inputs"])
    checked = set(checker["CORE"] + checker["BOOTSTRAP_SUPPORT"]) | {"z790_navi21_reference_efi"}
    if declared - checked:
        fail(f"HAO staging requires unchecked input rows: {sorted(declared - checked)}")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    folders = [hao / "pipeline/inputs/golden/26B131", hao / "pipeline/inputs/25G342",
               hao / "pipeline/inputs/common"]
    tables = [lock["rows"](str(folder)) for folder in folders]
    absent = set()
    for name in checker["CORE"] + checker["BOOTSTRAP_SUPPORT"]:
        found = next(((folder, table[name]) for folder, table in zip(folders, tables)
                      if name in table), None)
        if found is None:
            absent.add(name)
            continue
        folder, (expected, path) = found
        path = Path(path)
        if not path.exists():
            absent.add(name)
            continue
        if name in MISSING:
            fail(f"{name} already exists; this is not the expected bootstrap state")
        if path.is_symlink() and path.is_dir():
            fail(f"HAO cannot stage root directory symlink {name}; run normalize_stage_row_paths.py first")
        lock["source_check"](str(folder), name, str(path))
        actual = lock["row_hash"](str(folder), name, str(path))
        if expected != "-" and actual != expected:
            fail(f"Input row differs: {name}: {actual} != {expected}")
        problems = lock["check_row"](str(folder), name, str(path))
        if problems:
            fail(f"Input row failed HAO check: {name}: {'; '.join(problems)}")
    if absent != MISSING:
        fail(f"Expected only three BootKC-dependent missing rows; found {sorted(absent)}")
    reference = next(((folder, table["z790_navi21_reference_efi"])
                      for folder, table in zip(folders, tables)
                      if "z790_navi21_reference_efi" in table), None)
    if reference is None:
        fail("Private Z790 reference EFI row is missing")
    folder, (expected, path) = reference
    if Path(path).is_symlink() and Path(path).is_dir():
        fail("HAO cannot stage a root directory symlink for the private reference EFI")
    lock["source_check"](str(folder), "z790_navi21_reference_efi", str(path))
    if not Path(path).exists() or lock["row_hash"](str(folder), "z790_navi21_reference_efi", path) != expected:
        fail("Private Z790 reference EFI does not match its own locked row")
    if lock["check_row"](str(folder), "z790_navi21_reference_efi", path):
        fail("Private Z790 reference EFI failed HAO's structural check")
    gate = runpy.run_path(str(source / "ports/z790-navi21/firstboot/check_cryptex_efi.py"))
    try:
        gate["check"](Path(path))
    except (ValueError, KeyError, FileNotFoundError) as error:
        fail(f"Private Z790 reference EFI is missing CryptexFixup, -crypt_force_avx or -v: {error}")

    root = build_volume / ("z790-hao-bootstrap-26B131" + ("-" + args.attempt if args.attempt else ""))
    if root.exists():
        fail(f"Build folder exists; preserving it rather than overwriting: {root}")
    root.mkdir(mode=0o700)
    kit_work = root / "kit-work"
    record = root / "record"
    # HAO's default disk guard examines the source store, even though the kit
    # is placed on BUILD_VOLUME. The guarded checks above cover both volumes.
    env = dict(os.environ, KIT_ON_DRIVE=str(inputs_volume), HAO_DISK_FLOOR_GB="0")
    run_logged([sys.executable, "-I", hao / "pipeline/golden-run", recipe_path,
                "--stage-kit", "--link-on-target", "--work", kit_work,
                "--record", record, "--no-cryptex-cache", "--skip-optional", "caches"],
               root / "stage.log", env)
    staged = json.loads((record / "build.json").read_text())
    kit = kit_work / "share"
    kit_data = json.loads((kit / "kit.json").read_text())
    if (staged.get("status") != "kit staged" or not staged.get("prelinked_kc", {}).get("link_on_target")
            or kit_data.get("assembly") != "dev-z790-bootstrap"
            or any(key in kit_data.get("config", {}) for key in ("disk", "confirm_disk", "disk_identity", "image"))):
        fail("Staged kit is not the expected file-only bootstrap; no assembly started")
    if (kit / "patches.txt").read_text().splitlines() != [
            "oclp-hook darwin27-kernel darwin27_kernel tahoe_kmutil tahoe_kc_builder",
            "oclp-hook golden-gate-userspace golden_gate_userspace display_state_shim corewifi_compat display_install_helper codeid_carrier hao_runtime"]:
        fail("Staged bootstrap patches differ from the expected two; no assembly started")
    if free_gib(build_volume) < 150:
        fail("Less than 150 GiB remain after kit staging; image assembly was not started")
    assembly = root / "assembly"
    print("Staged nonbootable kit; starting file-backed assembly. Sudo password stays in Terminal.", flush=True)
    run_logged(["sudo", "/bin/sh", kit / "assembly-source/golden-assemble.sh",
                kit, assembly, "--no-cryptex-cache"], root / "assemble.log")
    result = json.loads((assembly / "work/build.json").read_text())
    bootkc = assembly / "work/BootKernelExtensions.kc"
    image = assembly / "target.img"
    if (result.get("status") != "assembled" or result.get("attached_device") is not None
            or result.get("configuration", {}).get("image") != str(image)
            or "disk" in result.get("configuration", {}) or not image.is_file()
            or not bootkc.is_file()):
        fail("Bootstrap assembly did not produce a detached file image and BootKC")
    evidence = {"status": "bootstrap-only; not bootable or deployable",
                "hao_commit": HAO_COMMIT, "target": "z790_navi21", "golden_build": "26B131",
                "donor_build": "25G342", "kit_json_sha256": sha256(kit / "kit.json"),
                "bootkc_path": str(bootkc), "bootkc_bytes": bootkc.stat().st_size,
                "bootkc_sha256": sha256(bootkc), "image_path": str(image),
                "image_bytes": image.stat().st_size,
                "build_record_sha256": sha256(assembly / "work/build.json")}
    (root / "bootstrap-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2), flush=True)
    print("Bootstrap BootKC ready for the three repair producers; ADATA was not used.", flush=True)


if __name__ == "__main__":
    main()
