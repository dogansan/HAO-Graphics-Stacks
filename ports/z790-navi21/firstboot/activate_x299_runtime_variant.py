#!/usr/bin/env python3.14
"""Recreate the reviewed X299 26B131 runtime inputs on dogansan's Tahoe host.

Uses a published HAO-owned runtime archive, the already registered Apple
images, and HAO's own place/make-on-mac and CodeID source producers. The
archive contains no completed Apple stubs or modified dyld. Every resulting
row must match the initial X299 variant. No image, EFI, snapshot or disk is
targeted.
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
import tarfile
import tempfile


HERE = Path(__file__).resolve().parent
HAO_SOURCE_URL = "https://github.com/lythka/hao-runtime.git"
ARCHIVE_URL = ("https://raw.githubusercontent.com/kgp-macPro/HAO-Graphics-Stacks/main/"
               "ports/z790-navi21/firstboot/assets/hao-runtime-26B131-5a7d3fc49758-public.tar.gz")
VARIANT_REASON = ("Initial X299 source-built hao-runtime 5a7d3fc variant for the Z790 first-boot "
                  "test. Contains HAO-owned binaries, generators and zeroed stub skeletons. "
                  "Apple-derived stubs and dyld are completed on the Tahoe host. No external "
                  "interface units, prebuilt ABI thunks or Swift async provider; AOT omitted. "
                  "See HAO-Graphics-Stacks/ports/z790-navi21/firstboot/runtime-support-variant.json.")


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


def row(hao, lock, name, folder):
    folder = hao / folder
    current, destination = lock["rows"](str(folder))[name]
    destination = Path(destination)
    if not destination.is_relative_to(hao / "store"):
        fail(f"Unexpected HAO destination for {name}: {destination}")
    return folder, current, destination


def replace_exact(path, old, new):
    body = path.read_text()
    if new in body:
        return
    if body.count(old) != 1:
        fail(f"Unexpected source text in {path}")
    path.write_text(body.replace(old, new))
    print(f"Updated {path}", flush=True)


def verify_archive(archive, spec):
    if not archive.is_file() or archive.is_symlink() or sha256(archive) != spec["runtime_archive_sha256"]:
        fail("The published runtime archive does not have the recorded SHA-256")
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        if not members or any(m.issym() or m.islnk() or m.name.startswith("/") or
                              ".." in Path(m.name).parts for m in members):
            fail("Runtime archive has an unexpected or unsafe member")
        if any("/payload/embed/stubs/" in m.name or m.name.endswith("/payload/replace/dyld")
               for m in members):
            fail("Runtime archive unexpectedly contains Apple-derived output")
        manifests = [m for m in members if m.name.endswith("/payload/payload-manifest.json")]
        if len(manifests) != 1:
            fail("Runtime archive lacks one payload manifest")
        body = bundle.extractfile(manifests[0]).read()
        if hashlib.sha256(body).hexdigest() != spec["runtime_payload_manifest_sha256"]:
            fail("Runtime archive payload manifest differs")
        manifest = json.loads(body)
        if manifest.get("commit") != spec["runtime_source_commit"] or manifest.get("os_build") != "26B131":
            fail("Runtime archive is for another source or OS build")


def prepare_runtime_source(hao, spec):
    classes_file = hao / "pipeline/release-classes.json"
    classes = json.loads(classes_file.read_text())
    runtime = classes["rows"]["hao_runtime"]
    current = runtime["source_sha256"]
    if current not in (spec["runtime_archive_canonical_sha256"], spec["runtime_archive_sha256"]):
        fail(f"Unexpected HAO runtime archive pin: {current}")
    if current == spec["runtime_archive_canonical_sha256"]:
        runtime["source_sha256"] = spec["runtime_archive_sha256"]
        runtime["url"] = ARCHIVE_URL
        runtime["reason"] = VARIANT_REASON
        classes_file.write_text(json.dumps(classes, indent=1) + "\n")
        print("Updated pipeline/release-classes.json for the named variant", flush=True)
    elif runtime.get("url") != ARCHIVE_URL or runtime.get("reason") != VARIANT_REASON:
        fail("Existing HAO runtime variant description differs")
    rowfile = hao / "pipeline/inputs/golden/26B131/hao_runtime"
    replace_exact(rowfile, spec["runtime_row_canonical_sha256"], spec["runtime_row_sha256"])
    replace_exact(rowfile, spec["runtime_payload_manifest_canonical_sha256"],
                  spec["runtime_payload_manifest_sha256"])
    patchfile = hao / "patches/hao-runtime/patch.json"
    patch = json.loads(patchfile.read_text())
    if patch.get("revision") not in (92, 93) or patch.get("validated") is not False:
        fail("Unexpected HAO runtime patch revision or validation state")
    if patch["revision"] == 92:
        patch["revision"] = 93
        patchfile.write_text(json.dumps(patch, indent=1) + "\n")
        print("Marked runtime variant as revision 93, validation pending", flush=True)
    readme = hao / "patches/hao-runtime/README.md"
    body = readme.read_text()
    new_revision = ("- r93 2026-12-17 Z790 first-boot candidate: source-identified initial X299 "
                    "hao_runtime variant from 5a7d3fc. No Z790 physical validation yet.\n")
    if new_revision not in body:
        marker = "## Revisions\n"
        if body.count(marker) != 1 or "- r92 2026-11-19" not in body:
            fail("Unexpected HAO runtime revision history")
        readme.write_text(body.replace(marker, marker + new_revision))


def runtime(hao, scratch, lock, spec):
    archive = HERE / spec["runtime_archive"]
    verify_archive(archive, spec)
    folder, current, destination = row(hao, lock, "hao_runtime", "pipeline/inputs/golden/26B131")
    if current not in (spec["runtime_row_canonical_sha256"], spec["runtime_row_sha256"]):
        fail("Unexpected HAO runtime row pin")
    prepare_runtime_source(hao, spec)
    if destination.exists() and lock["row_hash"](str(folder), "hao_runtime", str(destination)) == spec["runtime_row_sha256"]:
        if lock["check_row"](str(folder), "hao_runtime", str(destination)):
            fail("Existing runtime variant fails HAO's post-registration check")
        print("Runtime variant already verified", flush=True)
        return
    cache = scratch / "hao-runtime-x299-variant-cache" / "sha256"
    cache.mkdir(parents=True, exist_ok=True)
    cached = cache / spec["runtime_archive_sha256"]
    if cached.exists():
        if not cached.is_file() or cached.is_symlink() or sha256(cached) != spec["runtime_archive_sha256"]:
            fail("Existing runtime cache differs")
    else:
        temporary = cache / (cached.name + f".partial-{os.getpid()}")
        try:
            with archive.open("rb") as source, temporary.open("xb") as out:
                shutil.copyfileobj(source, out, 8 << 20)
            if sha256(temporary) != spec["runtime_archive_sha256"]:
                fail("Runtime archive changed during copying")
            temporary.replace(cached)
        finally:
            temporary.unlink(missing_ok=True)
    release = scratch / "z790-x299-runtime-variant-release.json"
    classes = json.loads((hao / "pipeline/release-classes.json").read_text())["rows"]
    body = {"assembly": "dev-z790-bootstrap", "assets": [{
        "row": "hao_runtime", "sha256": spec["runtime_archive_sha256"],
        "size": cached.stat().st_size,
        "completed_on_mac": classes["hao_runtime"]["made_on_mac_files"]}]}
    if release.exists() and json.loads(release.read_text()) != body:
        fail("Existing runtime release record differs")
    if not release.exists():
        release.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n")
    subprocess.run([sys.executable, "-I", str(hao / "pipeline/place"), str(release),
                    str(cache.parent)], check=True)
    # HAO mounts the System image with ownership enabled. Its root view must
    # copy setuid files that an ordinary user cannot read; make-on-mac then
    # drops back to the invoking user for hao-runtime-on-mac. A fresh work
    # directory avoids reusing a root-view left half-copied by a failed run.
    make_work = Path(tempfile.mkdtemp(prefix="hao-runtime-variant-work-", dir=scratch))
    print(f"HAO make-on-mac log: {make_work / 'make-on-mac.log'}", flush=True)
    print("HAO needs local administrator access to read protected System-image files; "
          "enter the password only in this Terminal.", flush=True)
    subprocess.run(["sudo", "-v"], check=True)
    subprocess.run(["sudo", "-n", sys.executable, "-I", str(hao / "pipeline/make-on-mac"),
                    str(release), "--only", "hao_runtime", "--work", str(make_work),
                    "--cache", str(cache.parent)], check=True)
    actual = lock["row_hash"](str(folder), "hao_runtime", str(destination))
    if actual != spec["runtime_row_sha256"] or lock["check_row"](str(folder), "hao_runtime", str(destination)):
        fail(f"Runtime payload differs: {actual}; preserved for review")
    print(f"Registered hao_runtime variant: {actual}", flush=True)


def codeid(hao, scratch, lock, spec):
    name = "codeid_carrier"
    folder, current, destination = row(hao, lock, name, "pipeline/inputs/common")
    if current not in (spec["codeid_row_canonical_sha256"], spec["codeid_row_sha256"]):
        fail("Unexpected HAO CodeID row pin")
    if destination.exists() and lock["row_hash"](str(folder), name, str(destination)) == spec["codeid_row_sha256"]:
        replace_exact(folder / name, spec["codeid_row_canonical_sha256"], spec["codeid_row_sha256"])
        if lock["check_row"](str(folder), name, str(destination)):
            fail("Existing CodeID variant fails HAO's post-registration check")
        print("CodeID variant already verified", flush=True)
        return
    source = scratch / "hao-runtime-5a7d3fc-source"
    if not source.exists():
        subprocess.run(["git", "clone", "--no-checkout", HAO_SOURCE_URL, str(source)], check=True)
    if source.is_symlink() or not source.is_dir():
        fail("Runtime source path is not a real directory")
    if output("git", "-C", source, "rev-parse", "--show-toplevel") != str(source.resolve()):
        fail("Runtime source path is not the Git worktree root")
    if output("git", "-C", source, "remote", "get-url", "origin") != HAO_SOURCE_URL:
        fail("Runtime source has an unexpected origin")
    if output("git", "-C", source, "rev-parse", "HEAD") != spec["runtime_source_commit"]:
        # A fresh clone of the current default branch omits this historical
        # commit; fetch the exact object before checkout. Also resumes a
        # previous --no-checkout clone whose first checkout failed.
        subprocess.run(["git", "-C", str(source), "fetch", "origin",
                        spec["runtime_source_commit"]], check=True)
        subprocess.run(["git", "-C", str(source), "checkout", "--detach",
                        spec["runtime_source_commit"]], check=True)
    if output("git", "-C", source, "rev-parse", "HEAD") != spec["runtime_source_commit"]:
        fail("Runtime source checkout is not at the pinned commit")
    if output("git", "-C", source, "status", "--porcelain"):
        fail("Runtime source checkout has changes")
    for relative, expected in spec["codeid_source_sha256"].items():
        if sha256(source / relative) != expected:
            fail(f"CodeID source differs: {relative}")
    products = scratch / "hao-codeid-variant-products"
    candidates = sorted(products.glob("codeid-carrier-*/build.json"))
    if not candidates:
        products.mkdir(exist_ok=True)
        subprocess.run([sys.executable, "-I", str(hao / "patches/golden-gate-userspace/src/codeid/make"),
                        str(products), "--hao-runtime", str(source)], check=True)
        candidates = sorted(products.glob("codeid-carrier-*/build.json"))
    if len(candidates) != 1:
        fail("Expected exactly one CodeID carrier build")
    artifact = candidates[0].parent
    actual = lock["row_hash"](str(folder), name, str(artifact))
    if actual not in (spec["codeid_row_canonical_sha256"], spec["codeid_row_sha256"]):
        fail(f"CodeID output has an unreviewed hash: {actual}; kept at {artifact}")
    if actual == spec["codeid_row_sha256"]:
        rowfile = folder / name
        replace_exact(rowfile, spec["codeid_row_canonical_sha256"], spec["codeid_row_sha256"])
    if os.path.lexists(destination):
        if not destination.is_symlink() or destination.resolve() != artifact.resolve():
            fail("CodeID HAO store destination already differs")
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.symlink_to(artifact.resolve(), target_is_directory=True)
    if lock["check_row"](str(folder), name, str(destination)):
        fail("CodeID row failed HAO's post-registration check")
    print(f"Registered {name}: {actual}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    args = parser.parse_args()
    work = args.work.resolve(strict=True)
    scratch_volume = args.scratch.resolve(strict=True)
    hao = work / "hao-patcher"
    spec = json.loads((HERE / "runtime-support-variant.json").read_text())
    if platform.machine() != "x86_64" or output("sw_vers", "-buildVersion") != "25G429":
        fail("Run only on dogansan's Intel Tahoe 25G429 host")
    if os.geteuid() == 0:
        fail("Run this wrapper as the ordinary user; it invokes sudo only for HAO make-on-mac")
    if not any(f" on {scratch_volume} (apfs," in line for line in output("mount").splitlines()):
        fail("Scratch path is not a mounted APFS volume")
    if os.statvfs(scratch_volume).f_bavail * os.statvfs(scratch_volume).f_frsize < 20 * (1 << 30):
        fail("Less than 20 GiB free on the APFS scratch volume")
    scratch = scratch_volume / "z790-hao-inputs"
    if not scratch.is_dir():
        fail("Prior Z790 inputs are missing")
    if output("git", "-C", hao, "rev-parse", "HEAD") != spec["hao_commit"]:
        fail("HAO source is not at the pinned commit")
    if not (hao / "pipeline/assemblies/dev-z790-bootstrap.json").is_file():
        fail("Z790 source patch is absent")
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    errors = []
    for name, producer in (("hao_runtime", runtime), ("codeid_carrier", codeid)):
        try:
            producer(hao, scratch, lock, spec)
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            print(f"Stopped independent {name}: {error}", file=sys.stderr, flush=True)
            errors.append(name)
    if errors:
        fail("Unresolved runtime-support rows: " + ", ".join(errors))
    subprocess.run([sys.executable, "-I", str(hao / "pipeline/patches.py"), "check"], check=True)
    print("Two source-identified X299 runtime support variants registered. ADATA was not used.")


if __name__ == "__main__":
    main()
