#!/usr/bin/env python3
"""Read-only kit, build-record and canonical input check before a Z790 image build."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("record", type=Path, help="golden-run record directory")
    parser.add_argument("hao", type=Path, help="HAO checkout used to stage the kit")
    args = parser.parse_args()
    kit = args.kit.resolve(strict=True)
    record = args.record.resolve(strict=True)
    hao = args.hao.resolve(strict=True)
    data = json.loads((kit / "kit.json").read_text())
    build = json.loads((record / "build.json").read_text())
    config = data.get("config", {})
    if data.get("schema") != 1 or data.get("assembly") != "z790-navi21-26B131":
        parser.error("this is not the pinned Z790 26B131 assembly kit")
    if config.get("size_bytes") != 107374182400:
        parser.error("unexpected image size")
    if config.get("environment", {}).get("HAO_TARGET_MODEL") != "MacPro7,1":
        parser.error("unexpected OpenCore target model")
    audit = json.loads((Path(__file__).with_name("z790-target-audit.json")).read_text())
    staged_data = kit / "target-data.json"
    if not staged_data.is_file() or json.loads(staged_data.read_text()) != audit:
        parser.error("staged Z790 target data lacks the published OpenCore reasons or kext provenance")
    if any(key in config for key in ("disk", "confirm_disk", "disk_identity", "image")):
        parser.error("kit already names a disk or image target")
    if "hao-opencore" not in [post.get("name") for post in config.get("posts", [])]:
        parser.error("final BootKC and EFI binding post is missing")
    for relative in ("assembly-source/golden-assemble.sh", "assembly-source/kit.py",
                     "py-x86_64/bin/python3.12", "assembly-source/esp/EFI/OC/config.plist"):
        if not (kit / relative).is_file():
            parser.error(f"kit file missing: {relative}")
    if build.get("status") != "kit staged" or build.get("recipe", {}).get("target") != "z790_navi21":
        parser.error("record does not describe a staged Z790 kit")
    if build.get("recipe", {}).get("golden_build") != "26B131" or build.get("recipe", {}).get("donor_build") != "25G342":
        parser.error("record has different Apple build inputs")
    if build.get("commit") != "b3367205d7244fb4289a186cb487fea3f3a40235":
        parser.error("record has a different pinned HAO source commit")
    if build.get("recipe", {}).get("inputs", {}).get("extensions") != "tahoe_navi21_extensions_donors":
        parser.error("staged Z790 kit selected the stock extensions row")
    if Path(build.get("workspace", "/missing")).resolve() != hao:
        parser.error("record does not name this HAO checkout")
    if Path(build.get("work", "/missing")).resolve() / "share" != kit:
        parser.error("record does not name this kit")
    for relative in ("golden-assemble.sh", "esp/EFI/OC/config.plist"):
        expected = build.get("source_files", {}).get(relative)
        actual = kit / "assembly-source" / relative
        if not expected or hashlib.sha256(actual.read_bytes()).hexdigest() != expected:
            parser.error(f"kit differs from build record: {relative}")

    # golden-run checks the copied role against its lock while staging. Recheck
    # the ten executable files in that exact staged copy before assembly.
    extension = kit / "assembly-inputs/extensions"
    extension_manifest = json.loads((extension / "manifest.json").read_text())
    overlay = extension_manifest.get("navi21_overlay", {})
    signed = overlay.get("signed_files_sha256", {})
    if (extension_manifest.get("operation") != "extensions" or
            extension_manifest.get("origin", {}).get("build") != "25G342" or
            len(signed) != 10 or
            not overlay.get("overlay_manifest_sha256")):
        parser.error("staged extensions input lacks the complete Navi 21 overlay")
    for relative, expected in signed.items():
        path = extension / "payload/extensions" / relative
        if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            parser.error(f"staged Navi 21 executable differs: {relative}")

    canonical = json.loads((Path(__file__).with_name("canonical-input-hashes.json")).read_text())
    if canonical.get("hao_commit") != build["commit"]:
        parser.error("canonical input manifest belongs to a different HAO commit")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    variants = json.loads((Path(__file__).with_name("verified-local-variants.json")).read_text())
    active = []
    for name, row in variants["rows"].items():
        folder = hao / canonical["rows"][name]["folder"]
        actual_pin = lock["rows"](str(folder))[name][0]
        if actual_pin == row["variant"]:
            active.append(name)
        elif actual_pin != row["canonical"]:
            parser.error(f"unknown Z790 input variant: {name}")
    if active and set(active) != set(variants["rows"]):
        parser.error("mixed canonical and local variant pins")
    if active:
        for name, row in variants["rows"].items():
            canonical["rows"][name] = dict(canonical["rows"][name], sha256=row["variant"])
    runtime_variants = json.loads((Path(__file__).with_name("runtime-support-variant.json")).read_text())
    if runtime_variants["hao_commit"] != build["commit"]:
        parser.error("runtime variant record belongs to a different HAO commit")
    for name, prefix in (("hao_runtime", "runtime"), ("codeid_carrier", "codeid")):
        if canonical["rows"][name]["sha256"] != runtime_variants[f"{prefix}_row_canonical_sha256"]:
            parser.error(f"runtime variant record has a different original HAO pin: {name}")
        folder = hao / canonical["rows"][name]["folder"]
        actual_pin = lock["rows"](str(folder))[name][0]
        if actual_pin == runtime_variants[f"{prefix}_row_sha256"]:
            canonical["rows"][name] = dict(canonical["rows"][name], sha256=actual_pin)
        elif actual_pin != runtime_variants[f"{prefix}_row_canonical_sha256"]:
            parser.error(f"unknown Z790 input variant: {name}")
    repair_report = json.loads((Path(__file__).with_name("kernel-repair-report-20261218.json")).read_text())
    repair_names = {"intel_commpage_abi", "kernel_repair_efi", "kernel_repair_binding"}
    if (repair_report.get("hao_commit") != build["commit"]
            or repair_report.get("bootstrap_bootkc_sha256") !=
            "ac43e1fe47a5debbeaae645f966df3d9a892dd91ccaee5b51e6a981e129a87db"
            or repair_report.get("binding_selftest") != "passed"
            or set(repair_report.get("row_hashes", {})) != repair_names):
        parser.error("Z790 kernel repair report does not match the reviewed bootstrap")
    lock_dir = hao / "pipeline/inputs/golden/26B131"
    repair_rows = lock["rows"](str(lock_dir))
    evidence_file = None
    for name in repair_names:
        variant = repair_report["row_hashes"][name]
        actual_pin, path = repair_rows[name]
        if actual_pin != variant:
            parser.error(f"Z790 repair row is not the measured local variant: {name}")
        candidate = Path(path).resolve(strict=True)
        artifact = next((part for part in candidate.parents if part.name ==
                         "z790-kernel-26B131-ac43e1fe47a5-repair-1"), None)
        if artifact is None:
            parser.error(f"Z790 repair row is outside the measured repair artifact: {name}")
        current = artifact / "repair-evidence.json"
        if evidence_file is not None and current != evidence_file:
            parser.error("Z790 repair rows do not share one evidence artifact")
        evidence_file = current
        canonical["rows"][name] = dict(canonical["rows"][name], sha256=variant)
    if evidence_file is None or not evidence_file.is_file():
        parser.error("Z790 repair evidence is missing")
    evidence = json.loads(evidence_file.read_text())
    if any(evidence.get(key) != repair_report[key] for key in
           ("hao_commit", "bootstrap_bootkc_sha256", "binding_selftest", "row_hashes")):
        parser.error("Z790 repair evidence differs from the tester's reported values")
    for name, spec in canonical["rows"].items():
        folder = hao / spec["folder"]
        row = lock["rows"](str(folder)).get(name)
        if row is None or row[0] != spec["sha256"]:
            parser.error(f"HAO input pin differs from public source: {name}")
    for name, spec in canonical["rows"].items():
        folder = hao / spec["folder"]
        _, path = lock["rows"](str(folder))[name]
        if not Path(path).exists():
            parser.error(f"HAO input is missing: {name}")
        if spec["sha256"] != "-" and lock["row_hash"](str(folder), name, str(path)) != spec["sha256"]:
            parser.error(f"HAO input failed its published hash: {name}")
        problems = lock["check_row"](str(folder), name, str(path))
        if problems:
            parser.error(f"HAO input failed its published hash: {name}: {'; '.join(problems)}")
    print("Z790 KIT AND PINNED INPUTS: PASS; final BootKC binding remains an image-build gate")


if __name__ == "__main__":
    main()
