#!/usr/bin/env python3
"""Activate five explicitly recorded Z790 input variants in a local HAO checkout.

Checks all produced artifacts and original HAO pins before changing source.
Only HAO input lock files and the display-shim edit expectation are changed.
Historical pipeline/images.json records are deliberately left untouched.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
PINNED = "b3367205d7244fb4289a186cb487fea3f3a40235"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hao", type=Path, default=Path.home() / "z790-hao-work/hao-patcher")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    parser.add_argument("--apply", action="store_true", help="write only the verified HAO lock and edit files")
    args = parser.parse_args()
    hao = args.hao.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True) / "z790-hao-inputs"
    if subprocess.check_output(["git", "-C", str(hao), "rev-parse", "HEAD"], text=True).strip() != PINNED:
        parser.error("HAO is not at the pinned source commit")
    if not (hao / "pipeline/assemblies/z790-navi21-26B131.json").is_file():
        parser.error("Z790 source patch is absent")
    spec = json.loads((HERE / "verified-local-variants.json").read_text())
    canonical = json.loads((HERE / "canonical-input-hashes.json").read_text())["rows"]
    if spec["hao_commit"] != PINNED or len(spec["rows"]) != 5:
        parser.error("unexpected variant manifest")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    changes = {}
    links = []
    for name, row in spec["rows"].items():
        pin = canonical[name]
        if pin["sha256"] != row["canonical"]:
            parser.error(f"public HAO pin differs for {name}")
        folder = hao / pin["folder"]
        rowfile = folder / name
        current, destination = lock["rows"](str(folder))[name]
        if current not in (row["canonical"], row["variant"]):
            parser.error(f"HAO has an unexpected {name} pin: {current}")
        artifact = scratch / row["candidate"]
        if not artifact.exists() or artifact.is_symlink():
            parser.error(f"produced {name} artifact missing or linked: {artifact}")
        actual = lock["row_hash"](str(folder), name, str(artifact))
        if actual != row["variant"]:
            parser.error(f"{name} output differs: {actual} != {row['variant']}")
        if name != "tahoe_boot_donors" and sha256(artifact) != actual:
            parser.error(f"{name} file hash differs")
        if name == "tahoe_boot_donors":
            manifest = artifact / "manifest.json"
            if not manifest.is_file() or len(json.loads(manifest.read_text()).get("entries", [])) != 134:
                parser.error("boot donor manifest is absent or not the reviewed 134-file role")
        oldtext = rowfile.read_text()
        oldline = f"{row['canonical']} {Path(destination).relative_to(hao)}"
        newline = f"{row['variant']} {Path(destination).relative_to(hao)}"
        if oldline not in oldtext and newline not in oldtext:
            parser.error(f"{name} lock file has unexpected content")
        changes[rowfile] = oldtext.replace(oldline, newline)
        destination = Path(destination)
        if not destination.is_relative_to(hao / "store"):
            parser.error(f"{name} destination is outside the HAO store")
        if os.path.lexists(destination) and (not destination.is_symlink()
                                             or destination.resolve() != artifact.resolve()):
            parser.error(f"{name} store destination already differs: {destination}")
        links.append((name, folder, artifact, destination))
        print(f"Verified local variant {name}: {actual}")
    editfile = hao / "patches/golden-gate-windowserver-filter/edits/dss-shim.json"
    edits = json.loads(editfile.read_text())
    display = spec["rows"]["display_state_shim"]
    if edits.get("expect", {}).get(display["canonical"]) != "4aaff013f45156a37e3408ae5f2d7f44a3deeebf587af8fc227274db37d2e719":
        parser.error("display shim edit specification has changed")
    current_post = edits["expect"].get(display["variant"])
    if current_post not in (None, spec["dss_post_edit_sha256"]):
        parser.error("display shim variant expectation has changed")
    edits["expect"][display["variant"]] = spec["dss_post_edit_sha256"]
    changes[editfile] = json.dumps(edits, indent=1) + "\n"
    # A changed helper input invalidates HAO's earlier MacBookPro9,2 validation digest.
    # Keep the older evidence in README, but do not claim that it validates this Z790 variant.
    for label, revision in (("golden-gate-windowserver-filter", 10),
                            ("golden-gate-corespotlight-compat", 9)):
        patchfile = hao / "patches" / label / "patch.json"
        patch = json.loads(patchfile.read_text())
        if patch.get("revision") not in (revision, revision + 1):
            parser.error(f"unexpected patch revision: {label}")
        if patch.get("revision") == revision:
            if patch.get("validated") is not True:
                parser.error(f"unexpected validation state: {label}")
            patch["revision"] = revision + 1
            patch["validated"] = False
            patch.pop("validated_revision", None)
            patch.pop("validated_digest", None)
            patch.pop("proven_on", None)
        elif patch.get("validated") is not False:
            parser.error(f"unexpected variant validation state: {label}")
        changes[patchfile] = json.dumps(patch, indent=1) + "\n"
        readme = patchfile.parent / "README.md"
        body = readme.read_text()
        notice = ("NEEDS VALIDATION on the Z790 26B131 variant. The prior laptop result used "
                  "HAO's canonical helper input; this variant requires a physical boot test.\n")
        if notice not in body:
            if "\n## Validation\n" not in body or "\n## Revisions\n" not in body:
                parser.error(f"unexpected patch README sections: {label}")
            body = body.replace("\n## Validation\n", "\n## Validation\n" + notice, 1)
            body = body.replace("\n## Revisions\n", ("\n## Revisions\n"
                f"- r{revision + 1} 2026-12-17 Z790 source-built helper variant; previous laptop validation "
                "does not cover this input. Physical validation pending.\n"), 1)
        changes[readme] = body
    if not args.apply:
        print("Read-only variant check passed; add --apply to update the local HAO checkout")
        return
    # All source and artifact checks have completed; no existing store item is replaced.
    for path, content in changes.items():
        if path.read_text() != content:
            path.write_text(content)
            print(f"Updated {path.relative_to(hao)}")
    for name, folder, artifact, destination in links:
        if not os.path.lexists(destination):
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.symlink_to(artifact.resolve(), target_is_directory=artifact.is_dir())
        current_pin, _ = lock["rows"](str(folder))[name]
        if lock["row_hash"](str(folder), name, str(destination)) != current_pin:
            parser.error(f"post-registration row hash differs for {name}")
        print(f"Registered {name} in the local HAO store")
    print("Five Z790 variants activated and registered; historical HAO image records unchanged. No disk or EFI was used.")


if __name__ == "__main__":
    main()
