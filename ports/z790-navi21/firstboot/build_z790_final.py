#!/usr/bin/env python3.14
"""Stage and assemble the final Z790 image as a file, then verify its EFI binding.

Run on the tester's Intel Tahoe 25G429 host as the regular user. This command
has no physical-disk argument and does not install or boot the result.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import runpy
import subprocess
import sys


HERE = Path(__file__).resolve().parent
BOOT = runpy.run_path(str(HERE / "build_z790_bootstrap.py"))
HAO_COMMIT = BOOT["HAO_COMMIT"]
GIB = BOOT["GIB"]
EXPECTED_SET = (
    "darwin27-kernel", "golden-gate-userspace", "hao-runtime",
    "golden-gate-dyld-internal", "golden-gate-launchd-warm",
    "golden-gate-windowserver-filter", "golden-gate-corespotlight-compat",
    "golden-gate-native-identities", "hao-opencore",
    "golden-gate-user-seed", "golden-gate-user-template",
    "golden-gate-font-registry", "golden-gate-icon-caches",
    "golden-gate-update-policy", "golden-gate-deep-sleep-off",
    "golden-gate-unsupported-daemons", "hao-command")
SKIPPED_CACHES = {"golden-gate-user-seed", "golden-gate-user-template",
                  "golden-gate-font-registry", "golden-gate-icon-caches"}
NAVI_ROW = "tahoe_navi21_extensions_donors"
NAVI_BUNDLES = ("AMDRadeonX6000MTLDriver.bundle", "AMDRadeonX6000Shared.bundle",
                "AMDShared.bundle", "AMDRadeonX6000GLDriver.bundle",
                "AMDRadeonVADriver2.bundle")


def fail(message):
    raise SystemExit(message)


def stage_input_audit(hao, source, recipe, audit_log):
    checker = runpy.run_path(str(HERE / "check_z790_input_rows.py"))
    needed = set(recipe["inputs"].values()) | {
        "kdk", "fl", "psp_2.0.5", "python_arm64", "python_x86_64",
        "python_site", "opencore_release", "z790_navi21_reference_efi"}
    for name in EXPECTED_SET:
        if name not in SKIPPED_CACHES:
            needed.update(json.loads((hao / "patches" / name / "patch.json").read_text()).get("inputs", []))
    checked = set(checker["CORE"] + checker["BOOTSTRAP_SUPPORT"]) | {
        "z790_navi21_reference_efi", NAVI_ROW}
    if needed - checked:
        fail(f"Final staging requires unchecked rows: {sorted(needed - checked)}")
    BOOT["run_logged"]([sys.executable, "-I", source / "ports/z790-navi21/firstboot/check_z790_input_rows.py",
                        "--hao", hao, "--bootstrap-support", "--hash"],
                       audit_log)


def graphics_input_audit(hao, recipe):
    if recipe.get("inputs", {}).get("extensions") != NAVI_ROW:
        fail("Z790 final image must select the checked Navi 21 extensions row")
    folder = hao / "pipeline/inputs/golden/26B131"
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    rows = lock["rows"](str(folder))
    if NAVI_ROW not in rows:
        fail("Z790 Navi 21 extensions row is absent")
    pin, path = rows[NAVI_ROW]
    path = Path(path)
    if path.is_symlink() or not path.is_dir() or not path.is_relative_to(hao / "store/artifacts"):
        fail("Z790 Navi 21 extensions row is not a real HAO store artifact")
    if lock["row_hash"](str(folder), NAVI_ROW, str(path)) != pin or lock["check_row"](str(folder), NAVI_ROW, str(path)):
        fail("Z790 Navi 21 extensions row differs from its lock")
    manifest = json.loads((path / "manifest.json").read_text())
    overlay = manifest.get("navi21_overlay", {})
    signed = overlay.get("signed_files_sha256", {})
    names = {f"System/Library/Extensions/{name}" for name in NAVI_BUNDLES}
    if (manifest.get("operation") != "extensions" or
            manifest.get("origin", {}).get("build") != "25G342" or
            overlay.get("source_row_sha256") != rows["tahoe_extensions_donors"][0] or
            not re.fullmatch(r"[0-9a-f]{64}", overlay.get("overlay_manifest_sha256", "")) or
            len(signed) != 10 or
            any(not relative.startswith(tuple(name + "/" for name in names)) or
                BOOT["sha256"](path / "payload/extensions" / relative) != digest
                for relative, digest in signed.items())):
        fail("Z790 Navi 21 role lacks the verified five-bundle overlay")
    return path, manifest


def verify_final(assembly, kit, record):
    image = assembly / "target.img"
    work = assembly / "work"
    build = json.loads((work / "build.json").read_text())
    if (build.get("status") != "assembled" or build.get("attached_device") is not None
            or build.get("configuration", {}).get("image") != str(image)
            or "disk" in build.get("configuration", {}) or not image.is_file()
            or image.stat().st_size != 100 * GIB):
        fail("Final assembly is not a detached 100 GiB file image")
    bootkc = work / "BootKernelExtensions.kc"
    manifest_path = work / "boot-efi/manifest.json"
    binder_path = work / "post/hao-opencore/kc-binder.json"
    if not all(path.is_file() for path in (bootkc, manifest_path, binder_path)):
        fail("Final BootKC, EFI manifest or repair binding record is missing")
    manifest, binder = (json.loads(path.read_text()) for path in (manifest_path, binder_path))
    kc_hash = BOOT["sha256"](bootkc)
    if (manifest.get("schema") != 1 or manifest.get("kind") != "hao-prepared-efi"
            or manifest.get("os_build") != "26B131"
            or manifest.get("model") not in (None, "MacPro7,1")
            or manifest.get("kernel_collection_sha256") != kc_hash
            or manifest.get("kernel_repairs_applied") is not True
            or binder.get("boot_kc_sha256") != kc_hash
            or binder.get("mode") not in ("binder", "binder-only")
            or not binder.get("files") or not binder.get("patches")):
        fail("Final EFI and kernel repairs are not bound to the same BootKC")
    table = binder.get("commpage_table", {})
    binary_hashes = table.get("kext_binary_sha256", {})
    if not re.fullmatch(r"[0-9a-f]{64}", binary_hashes.get("installed", "")):
        fail("Final IntelCommpage binding has no installed binary hash")
    efi_root = work / "boot-efi/payload"
    files = manifest.get("files", {})
    if not files or any((efi_root / name).is_symlink() or not (efi_root / name).is_file()
                        or BOOT["sha256"](efi_root / name) != digest
                        for name, digest in files.items()):
        fail("Image-generated EFI differs from its manifest")
    if any(path.is_file() and path.relative_to(efi_root).as_posix() not in files
           for path in efi_root.rglob("*")):
        fail("Image-generated EFI contains files missing from its manifest")
    commpage = efi_root / "EFI/OC/Kexts/IntelCommpage.kext/Contents/MacOS/IntelCommpage"
    if not commpage.is_file() or BOOT["sha256"](commpage) != binary_hashes["installed"]:
        fail("Final EFI IntelCommpage differs from the binder's installed binary")
    config = efi_root / "EFI/OC/config.plist"
    if not config.is_file():
        fail("Image-generated OpenCore config is absent")
    parsed = plistlib.loads(config.read_bytes())
    gate = runpy.run_path(str(HERE / "check_cryptex_efi.py"))
    try:
        gate["check"](efi_root)
    except (ValueError, KeyError, FileNotFoundError) as error:
        fail(f"Final Z790 EFI is missing CryptexFixup, -crypt_force_avx or -v: {error}")
    if parsed["PlatformInfo"]["Generic"]["SystemProductName"] != "MacPro7,1":
        fail("Image-generated EFI uses another SMBIOS")
    args = parsed["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]["boot-args"]
    if "-radvesa" in args.split() or args.split().count("agdpmod=pikera") != 1:
        fail("The final GPU boot EFI needs agdpmod=pikera and no -radvesa")
    apple_guid = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
    if ("prev-lang:kbd" in parsed["NVRAM"]["Add"][apple_guid] or
            "prev-lang:kbd" not in parsed["NVRAM"]["Delete"][apple_guid]):
        fail("The final EFI must clear prev-lang:kbd for Golden Gate Language Chooser")
    validator = kit / "oclp/payloads/OpenCore/ocvalidate"
    if not validator.is_file():
        fail("Staged OpenCore validator is absent")
    BOOT["run_logged"]([validator, config], assembly.parent / "ocvalidate.log")
    return {"status": "file-backed final image assembled and EFI bound; physical boot not tested",
            "hao_commit": HAO_COMMIT, "target": "z790_navi21", "golden_build": "26B131",
            "donor_build": "25G342", "kit_json_sha256": BOOT["sha256"](kit / "kit.json"),
            "image_path": str(image), "image_bytes": image.stat().st_size,
            "image_sha256": BOOT["sha256"](image),
            "bootkc_sha256": kc_hash, "binder_mode": binder["mode"],
            "binder_record_sha256": BOOT["sha256"](binder_path),
            "efi_path": str(efi_root / "EFI"),
            "efi_manifest_sha256": BOOT["sha256"](manifest_path),
            "efi_config_sha256": BOOT["sha256"](config),
            "build_record_sha256": BOOT["sha256"](work / "build.json")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--build-volume", type=Path,
                        default=Path(os.environ.get("Z790_BUILD_VOLUME", "/Volumes/HAOIMG")))
    parser.add_argument("--inputs-volume", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", args.attempt):
        fail("Attempt must be 1-32 lowercase letters, digits or hyphens")
    if platform.machine() != "x86_64" or BOOT["command"]("sw_vers", "-buildVersion") != "25G429":
        fail("Run on dogansan's Intel Tahoe 25G429 host")
    if os.geteuid() == 0:
        fail("Start as the regular Tahoe user; only assembly asks for sudo")
    work = args.work.resolve(strict=True)
    hao, source = ((work / name).resolve(strict=True) for name in ("hao-patcher", "HAO-Graphics-Stacks"))
    build_volume, inputs_volume = (path.resolve(strict=True) for path in
                                   (args.build_volume, args.inputs_volume))
    if BOOT["command"]("git", "-C", hao, "rev-parse", "HEAD") != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    if (not BOOT["mounted_apfs"](build_volume) or not BOOT["mounted_apfs"](inputs_volume)
            or build_volume == inputs_volume or build_volume == Path("/")):
        fail("Build and input paths must be different mounted APFS volume roots")
    if BOOT["free_gib"](build_volume) < 240 or BOOT["free_gib"](inputs_volume) < 15:
        fail("Need 240 GiB free on the image build volume and 15 GiB on the input volume")
    recipe_path = hao / "pipeline/assemblies/z790-navi21-26B131.json"
    recipe = json.loads(recipe_path.read_text())
    if (recipe.get("target"), recipe.get("golden_build"), recipe.get("donor_build"),
            recipe.get("patch_set"), recipe.get("size_bytes")) != (
            "z790_navi21", "26B131", "25G342", "z790_navi21", 100 * GIB):
        fail("Final recipe differs from the reviewed Z790 plan")
    graphics_input_audit(hao, recipe)
    target = json.loads((hao / "pipeline/targets/z790_navi21.json").read_text())
    if target.get("model") != "MacPro7,1" or "6800 XT" not in target.get("gpu", ""):
        fail("Z790 target identity differs from the reviewed plan")
    audit = json.loads((HERE / "z790-target-audit.json").read_text())
    if target.get("platform_data") != audit:
        fail("Z790 target reasons or kext provenance differ from the published audit; run sync_z790_target_data.py")
    reference_row = hao / "pipeline/inputs/25G342/z790_navi21_reference_efi"
    rows = [line.split(maxsplit=1) for line in reference_row.read_text().splitlines()
            if line.strip() and not line.startswith("#")]
    if len(rows) != 1 or len(rows[0]) != 2:
        fail("Expected exactly one locked private Z790 reference EFI")
    reference = Path(rows[0][1])
    if not reference.is_absolute():
        reference = hao / reference
    gate = runpy.run_path(str(HERE / "check_cryptex_efi.py"))
    try:
        gate["check"](reference)
    except (ValueError, KeyError, FileNotFoundError) as error:
        fail(f"Private Z790 reference EFI is missing CryptexFixup, -crypt_force_avx or -v: {error}")
    reference_config = plistlib.loads((reference / "EFI/OC/config.plist").read_bytes())
    reference_args = reference_config["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]["boot-args"].split()
    if "-radvesa" in reference_args or reference_args.count("agdpmod=pikera") != 1:
        fail("Private Z790 reference EFI needs agdpmod=pikera and no -radvesa")
    apple_guid = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
    if ("prev-lang:kbd" in reference_config["NVRAM"]["Add"][apple_guid] or
            "prev-lang:kbd" not in reference_config["NVRAM"]["Delete"][apple_guid]):
        fail("Private Z790 reference EFI must clear prev-lang:kbd")
    patch_set = [line for line in (hao / "pipeline/sets/z790_navi21.txt").read_text().splitlines()
                 if line and not line.startswith("#")]
    if tuple(patch_set) != EXPECTED_SET:
        fail("Final patch set changed")
    for relative in ("pipeline/golden-run", "patches/golden-gate-userspace/src/cryptex.py"):
        actual = subprocess.check_output([
            "git", "-c", "diff.mnemonicPrefix=false", "-c", "diff.noprefix=false",
            "-C", str(hao), "diff", "--no-ext-diff", "--no-textconv", "--no-color",
            "--binary", "--unified=3", "--abbrev=7", "--src-prefix=a/",
            "--dst-prefix=b/", "HEAD", "--", relative])
        if actual != BOOT["published_diff"](source, relative):
            fail(f"{relative} differs from the published Z790 source patch")
    if (hao / "pipeline/stages/golden-assemble.sh").read_bytes() != subprocess.check_output(
            ["git", "-C", str(hao), "show", "HEAD:pipeline/stages/golden-assemble.sh"]):
        fail("HAO assembler differs from its pinned source")
    root = build_volume / f"z790-hao-final-26B131-{args.attempt}"
    if root.exists():
        fail(f"Build folder exists; preserving it: {root}")
    root.mkdir(mode=0o700)
    try:
        stage_input_audit(hao, source, recipe, root / "input-audit.log")
        env = dict(os.environ, KIT_ON_DRIVE=str(inputs_volume), HAO_DISK_FLOOR_GB="0")
        kit_work, record = root / "kit-work", root / "record"
        BOOT["run_logged"]([sys.executable, "-I", hao / "pipeline/golden-run", recipe_path,
                            "--stage-kit", "--link-on-target", "--work", kit_work,
                            "--record", record, "--no-cryptex-cache", "--skip-optional", "caches"],
                           root / "stage.log", env)
        kit = kit_work / "share"
        plan = BOOT["command"](sys.executable, "-I", hao / "pipeline/patches.py", "plan",
                               hao / "pipeline/profiles/z790_navi21.json",
                               hao / "pipeline/targets/z790_navi21.json", "26B131/25G342",
                               "--skip-optional", "caches")
        if (kit / "patches.txt").read_text().strip() != plan:
            fail("Staged patch list differs from the reviewed optional-cache-free plan")
        BOOT["run_logged"]([sys.executable, "-I", source / "ports/z790-navi21/firstboot/check_z790_kit.py",
                            kit, record, hao], root / "kit-check.log")
        if BOOT["free_gib"](build_volume) < 150:
            fail("Less than 150 GiB remain after kit staging; image assembly was not started")
        assembly = root / "assembly"
        BOOT["run_logged"](["sudo", "/bin/sh", kit / "assembly-source/golden-assemble.sh",
                            kit, assembly, "--no-cryptex-cache"], root / "assemble.log")
        # HAO's generic hao-opencore post deliberately removes -v. The Z790
        # first-boot image requires it; update only the detached file image's
        # ESP and its exported EFI, then recheck the complete build evidence.
        BOOT["run_logged"](["sudo", sys.executable, "-I",
                            source / "ports/z790-navi21/firstboot/finalize_navi21_efi.py",
                            "--final-root", root, "--apply"], root / "efi-finalize.log")
        evidence = json.loads((root / "final-evidence.json").read_text())
        print(json.dumps(evidence, indent=2), flush=True)
        print("Final file image and EFI verified locally; ADATA was not used.", flush=True)
    except BaseException:
        print(f"Stopped; preserving all logs and files under {root}", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
