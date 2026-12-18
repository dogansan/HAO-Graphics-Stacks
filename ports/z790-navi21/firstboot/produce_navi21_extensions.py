#!/usr/bin/env python3
"""Bind a verified 25G342 Navi 21 overlay to a new HAO extensions input.

Run as the regular user on dogansan's working Intel Tahoe host. The only
destinations are a new HAO store artifact, one new input row, and the Z790
file-image recipe. No installed system, boot EFI, image or disk is edited.
"""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
ROW = "tahoe_navi21_extensions_donors"
STOCK_ROW = "tahoe_extensions_donors"
EXT = Path("System/Library/Extensions")
BUNDLES = (
    "AMDRadeonX6000MTLDriver.bundle",
    "AMDRadeonX6000Shared.bundle",
    "AMDShared.bundle",
    "AMDRadeonX6000GLDriver.bundle",
    "AMDRadeonVADriver2.bundle",
)
SUBTYPE_REWRITES = {
    "AMDRadeonX6000GLDriver.bundle/Contents/MacOS/AMDRadeonX6000GLDriver",
    "AMDShared.bundle/Contents/PlugIns/libAMDNTPlugin.dylib",
}
SIGNATURES = {f"{name}/Contents/_CodeSignature/CodeResources" for name in BUNDLES}


def fail(message):
    raise SystemExit(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def command(*argv):
    return subprocess.check_output([str(x) for x in argv], text=True).strip()


def overlay_check(overlay, expected_hash):
    if not overlay.is_dir() or overlay.is_symlink():
        fail("Navi 21 overlay is missing or is a symlink")
    manifest_path = overlay / "manifest.json"
    if not manifest_path.is_file() or sha(manifest_path) != expected_hash:
        fail("Navi 21 overlay manifest differs from the reported SHA-256")
    data = json.loads(manifest_path.read_text())
    reported = json.loads((REPO / "evidence/navi21-z790-dogansan-offline-25g342.json").read_text())
    if data != reported:
        fail("Navi 21 overlay differs from dogansan's published offline manifest")
    local = json.loads((REPO / "evidence/navi21-z790-offline-check-25g342.json").read_text())
    if (data.get("donor") != "Tahoe 25G342" or
            data.get("target") != "HAO Golden Gate 26B131, Navi 21 1002:73bf" or
            data.get("status") != "offline-candidate-only" or
            data.get("amdshared_shell_info_sha256") != local["amdshared_shell_info_sha256"] or
            data.get("extractor_sha256") != local["extractor_sha256"] or
            data.get("checker_sha256") != local["checker_sha256"] or
            data.get("amd_extension_dependencies_present") != local["amd_extension_dependencies_present"] or
            set(data.get("x86_64h_to_x86_64_subtype_rewrites", [])) != SUBTYPE_REWRITES):
        fail("Navi 21 overlay has unexpected donor, dependency or subtype provenance")
    extracted = data.get("extracted", {})
    if ({key: value.get("sha256_unsigned") for key, value in extracted.items()} !=
            {key: value["sha256_unsigned"] for key, value in local["extracted"].items()}):
        fail("Navi 21 unsigned cache extractions differ from the checked 25G342 donor")
    signed = data.get("signed_files_sha256", {})
    if set(signed) != set(local["signed_files_sha256"]):
        fail("Navi 21 signed executable inventory differs from the checked candidate")
    for relative, expected in signed.items():
        path = overlay / relative
        if not path.is_file() or path.is_symlink() or sha(path) != expected:
            fail(f"Navi 21 signed executable differs: {relative}")
    for name in BUNDLES:
        bundle = overlay / EXT / name
        if not bundle.is_dir() or any(p.is_symlink() for p in bundle.rglob("*")):
            fail(f"Navi 21 bundle is absent or contains a symlink: {name}")
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(bundle)],
                       check=True, capture_output=True)
    return data


def compose_role(stock, overlay, output, source_hash, overlay_hash):
    """Produce a complete extensions role, changing only ten Mach-O files and five signatures."""
    manifest = json.loads((stock / "manifest.json").read_text())
    if (manifest.get("schema") != 1 or manifest.get("operation") != "extensions" or
            manifest.get("origin", {}).get("build") != "25G342" or
            manifest.get("origin", {}).get("installer_sha256") !=
            "3d9551b7a18c1fa2f86e7002a132ec3db34d7915fa842cb1e890480b51be4ef3" or
            manifest.get("replacement_policy") != "replace-maximal-declared-roots"):
        fail("Stock extensions role has unexpected source or replacement policy")
    rows = {r["path"]: copy.deepcopy(r) for r in manifest["entries"]}
    if len(rows) != len(manifest["entries"]):
        fail("Stock extensions role has duplicate manifest paths")
    added = set()
    changed = set()
    signed = json.loads((overlay / "manifest.json").read_text())["signed_files_sha256"]
    expected_add = {str(EXT / name) for name in
                    json.loads((overlay / "manifest.json").read_text())["extracted"]}
    expected_changed = {str(EXT / name) for name in SUBTYPE_REWRITES | SIGNATURES}
    # A full bundle comparison prevents an unnoticed resource/Info.plist edit.
    for name in BUNDLES:
        old = stock / "payload/extensions" / EXT / name
        new = overlay / EXT / name
        if not old.is_dir():
            fail(f"Stock extensions role lacks the 25G342 bundle shell: {name}")
        old_paths = {p.relative_to(old): p for p in old.rglob("*") if p.is_file()}
        new_paths = {p.relative_to(new): p for p in new.rglob("*") if p.is_file()}
        if old_paths.keys() - new_paths.keys():
            fail(f"Navi 21 bundle omits a stock file: {name}")
        for relative, source in new_paths.items():
            logical = EXT / name / relative
            key = logical.as_posix()
            prior = old_paths.get(relative)
            if prior is None:
                if key not in expected_add or key in rows:
                    fail(f"Unexpected new Navi 21 file: {key}")
                added.add(key)
            elif sha(source) != sha(prior):
                if key not in expected_changed or key not in rows:
                    fail(f"Unexpected Navi 21 modification: {key}")
                changed.add(key)
            else:
                continue
            destination = output / "payload/extensions" / logical
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            if prior is None:
                os.chmod(destination, 0o755)
                rows[key] = dict(role="extensions", path=key, kind="file",
                                 size=destination.stat().st_size, sha256=sha(destination),
                                 uid=0, gid=0, mode="755", flags="80020",
                                 mtime_ns=None, xattrs={},
                                 metadata_source="25G342 sibling executable",
                                 source="navi21-overlay/" + key)
            else:
                rows[key]["size"] = destination.stat().st_size
                rows[key]["sha256"] = sha(destination)
                rows[key]["source"] = "navi21-overlay/" + key
                rows[key]["transformation"] = "25G342 signed Navi 21 candidate"
            if key in signed and rows[key]["sha256"] != signed[key]:
                fail(f"Signed executable differs during packaging: {key}")
    if added != expected_add or changed != expected_changed:
        fail(f"Navi 21 role delta is incomplete: added {len(added)}/{len(expected_add)}, "
             f"modified {len(changed)}/{len(expected_changed)}")
    for name in BUNDLES:
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict",
                        str(output / "payload/extensions" / EXT / name)],
                       check=True, capture_output=True)
    manifest["entries"] = [rows[key] for key in sorted(rows)]
    selected = list(rows.values())
    manifest["totals"]["extensions"] = dict(
        files=sum(r["kind"] == "file" for r in selected),
        symlinks=sum(r["kind"] == "symlink" for r in selected),
        directories=sum(r["kind"] == "directory" for r in selected),
        regular_bytes=sum(r["size"] for r in selected if r["kind"] == "file"))
    manifest["navi21_overlay"] = dict(source_row_sha256=source_hash,
                                      overlay_manifest_sha256=overlay_hash,
                                      signed_files_sha256=signed,
                                      added_paths=sorted(added), modified_paths=sorted(changed))
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (output / "build.json").write_text(json.dumps(dict(
        operation="navi21-extensions", donor="25G342", target="26B131",
        source_row_sha256=source_hash, overlay_manifest_sha256=overlay_hash,
        manifest_sha256=sha(output / "manifest.json"),
        scope="file-only HAO extensions input; no image, EFI or disk"),
        indent=2, sort_keys=True) + "\n")
    return manifest


def verify_role(stock, overlay, artifact, source_hash, overlay_hash):
    """Audit a preserved artifact before adding or reusing its HAO lock row."""
    if artifact.is_symlink() or not artifact.is_dir():
        fail("Preserved Navi 21 role is absent or a symlink")
    source = json.loads((stock / "manifest.json").read_text())
    manifest_path = artifact / "manifest.json"
    record_path = artifact / "build.json"
    if not manifest_path.is_file() or not record_path.is_file():
        fail("Preserved Navi 21 role lacks its manifest or build record")
    manifest = json.loads(manifest_path.read_text())
    record = json.loads(record_path.read_text())
    signed = json.loads((overlay / "manifest.json").read_text())["signed_files_sha256"]
    expected_add = {str(EXT / name) for name in
                    json.loads((overlay / "manifest.json").read_text())["extracted"]}
    expected_changed = {str(EXT / name) for name in SUBTYPE_REWRITES | SIGNATURES}
    details = manifest.get("navi21_overlay", {})
    if (manifest.get("schema") != 1 or manifest.get("operation") != "extensions" or
            manifest.get("origin") != source.get("origin") or
            manifest.get("replacement_policy") != source.get("replacement_policy") or
            details.get("source_row_sha256") != source_hash or
            details.get("overlay_manifest_sha256") != overlay_hash or
            details.get("signed_files_sha256") != signed or
            set(details.get("added_paths", [])) != expected_add or
            set(details.get("modified_paths", [])) != expected_changed or
            record.get("operation") != "navi21-extensions" or
            record.get("source_row_sha256") != source_hash or
            record.get("overlay_manifest_sha256") != overlay_hash or
            record.get("manifest_sha256") != sha(manifest_path)):
        fail("Preserved Navi 21 role provenance differs from the checked overlay")
    old = {row["path"]: row for row in source["entries"]}
    new = {row["path"]: row for row in manifest["entries"]}
    if (len(new) != len(manifest["entries"]) or set(new) != set(old) | expected_add or
            any(new[key] != value for key, value in old.items() if key not in expected_changed)):
        fail("Preserved Navi 21 role changes files outside the reviewed delta")
    payload = artifact / "payload/extensions"
    extensions = payload / EXT
    actual_paths = {EXT.as_posix()} | {
        p.relative_to(payload).as_posix() for p in extensions.rglob("*")}
    if actual_paths != set(new):
        fail("Preserved Navi 21 role has missing or extra payload paths")
    for key, row in new.items():
        path = payload / key
        if row["kind"] == "symlink":
            if not path.is_symlink() or str(path.readlink()) != row["link_target"]:
                fail(f"Preserved Navi 21 role link differs: {key}")
            continue
        expected_mode = (stat.S_IMODE((stock / "payload/extensions" / key).stat().st_mode)
                         if key in old else 0o755)
        if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) != expected_mode:
            fail(f"Preserved Navi 21 role has an unexpected mode or link: {key}")
        if row["kind"] == "file":
            if not path.is_file() or path.stat().st_size != row["size"] or sha(path) != row["sha256"]:
                fail(f"Preserved Navi 21 role file differs: {key}")
        elif row["kind"] != "directory" or not path.is_dir():
            fail(f"Preserved Navi 21 role has an unexpected entry kind: {key}")
    for key in expected_add | expected_changed:
        source_file = overlay / key
        if not source_file.is_file() or sha(source_file) != new[key]["sha256"]:
            fail(f"Preserved Navi 21 role differs from the signed candidate: {key}")
    for name in BUNDLES:
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict",
                        str(extensions / name)], check=True, capture_output=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--overlay", type=Path, default=Path(os.environ.get(
        "Z790_SCRATCH", "/Volumes/HAOBUILD")) /
        "z790-hao-inputs/navi21-userspace-25G342-z790-candidate-1")
    parser.add_argument("--expected-manifest-sha256", required=True)
    args = parser.parse_args()
    if platform.machine() != "x86_64" or command("sw_vers", "-buildVersion") != "25G429":
        fail("Run on dogansan's Intel Tahoe 25G429 host")
    if os.geteuid() == 0:
        fail("Run as the regular Tahoe user")
    work = args.work.resolve(strict=True)
    hao = (work / "hao-patcher").resolve(strict=True)
    overlay = args.overlay.resolve(strict=True)
    if command("git", "-C", hao, "rev-parse", "HEAD") != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    digest = args.expected_manifest_sha256
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        fail("Expected a full lowercase overlay manifest SHA-256")
    overlay_check(overlay, digest)
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    lock_dir = hao / "pipeline/inputs/golden/26B131"
    stock_hash, stock_path = lock["rows"](str(lock_dir))[STOCK_ROW]
    stock_path = Path(stock_path)
    if (not stock_path.is_dir() or stock_path.is_symlink() or
            lock["row_hash"](str(lock_dir), STOCK_ROW, str(stock_path)) != stock_hash or
            lock["check_row"](str(lock_dir), STOCK_ROW, str(stock_path))):
        fail("Stock 25G342 extensions input does not match its HAO lock")
    if stock_hash != "e0b2c6cf2180a8614d914114d4413ee4a8e0ebf6b19850a1d01ce922fb0a8595":
        fail("HAO stock extensions pin changed")
    recipe_path = hao / "pipeline/assemblies/z790-navi21-26B131.json"
    recipe = json.loads(recipe_path.read_text())
    if (recipe.get("target"), recipe.get("golden_build"), recipe.get("donor_build"),
            recipe.get("inputs", {}).get("extensions")) not in (
            ("z790_navi21", "26B131", "25G342", STOCK_ROW),
            ("z790_navi21", "26B131", "25G342", ROW)):
        fail("Z790 image recipe has unexpected extensions selection")
    artifact_name = f"navi21-extensions-25G342-26B131-{digest[:12]}"
    artifact = hao / "store/artifacts" / artifact_name
    rowfile = lock_dir / ROW
    artifact.parent.mkdir(parents=True, exist_ok=True)
    if not artifact.exists() and not artifact.is_symlink():
        if rowfile.exists():
            fail("Navi 21 lock row exists without its artifact; preserve both for review")
        with tempfile.TemporaryDirectory(prefix=".navi21-extensions-", dir=artifact.parent) as temp:
            staged = Path(temp) / artifact_name
            subprocess.run(["/usr/bin/ditto", str(stock_path), str(staged)], check=True)
            compose_role(stock_path, overlay, staged, stock_hash, digest)
            staged.rename(artifact)
    verify_role(stock_path, overlay, artifact, stock_hash, digest)
    row_text = ("# Z790-only 25G342 extensions with the checked Navi 21 userspace overlay.\n"
                "# hash: without build.json\n"
                f"- store/artifacts/{artifact_name}\n")
    with tempfile.TemporaryDirectory(prefix=".navi21-lock-", dir=lock_dir) as temp:
        temporary_lock = Path(temp) / "lock"
        temporary_lock.mkdir()
        (temporary_lock / ROW).write_text(row_text)
        role_hash = lock["row_hash"](str(temporary_lock), ROW, str(artifact))
        (temporary_lock / ROW).write_text(row_text.replace("- store/", role_hash + " store/"))
        if lock["check_row"](str(temporary_lock), ROW, str(artifact)):
            fail("New Navi 21 HAO role failed its structural check")
    if rowfile.exists():
        current_pin, current_path = lock["rows"](str(lock_dir))[ROW]
        if (current_pin, Path(current_path)) != (role_hash, artifact):
            fail("Existing Navi 21 lock row differs from the verified artifact")
    else:
        with tempfile.NamedTemporaryFile(mode="w", prefix=".navi21-row-", dir=lock_dir,
                                         delete=False) as handle:
            handle.write(row_text.replace("- store/", role_hash + " store/"))
            pending = Path(handle.name)
        pending.replace(rowfile)
    if recipe["inputs"]["extensions"] == STOCK_ROW:
        recipe["inputs"]["extensions"] = ROW
        with tempfile.NamedTemporaryFile(mode="w", prefix=".navi21-recipe-",
                                         dir=recipe_path.parent, delete=False) as handle:
            handle.write(json.dumps(recipe, indent=2) + "\n")
            pending = Path(handle.name)
        pending.replace(recipe_path)
    actual = lock["row_hash"](str(lock_dir), ROW, str(artifact))
    if actual != role_hash:
        fail(f"Published Z790 extensions row differs: {actual} != {role_hash}")
    print(f"Registered {ROW}: {role_hash}")
    print(f"Overlay manifest: {digest}")
    print("Selected the new role in the Z790 final image recipe only.")
    print("No installed system, EFI, image, kernel collection or physical disk was changed.")


if __name__ == "__main__":
    main()
