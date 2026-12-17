#!/usr/bin/env python3.14
"""Derive and register three Z790 kernel-repair rows from dogansan's measured BootKC.

Run only on the owner's Tahoe 25G429 host. This produces files in HAO's store
and changes three local HAO input-row text files. It has no disk or EFI target.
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
import time


HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
BOOTKC_SHA256 = "ac43e1fe47a5debbeaae645f966df3d9a892dd91ccaee5b51e6a981e129a87db"
BOOTKC_BYTES = 68108288
KERNEL_SHA256 = "3c9317518535791503970fbec322b9bba70e91f3a233536205ccd77b047ffc83"
KIT_SHA256 = "56cf5896414dd471f953d02fc713121925351c375f9bf8a81482895a082a3213"
BUILD_RECORD_SHA256 = "0ae151f47184204b22c3373eb8a4562883c1be779061b5a8f75fb00251d8820d"
ROWS = ("intel_commpage_abi", "kernel_repair_efi", "kernel_repair_binding")


def fail(message):
    raise SystemExit(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def command(*args):
    return subprocess.check_output([str(arg) for arg in args], text=True).strip()


def run_logged(label, args, log):
    print("Producing", label, flush=True)
    with log.open("a") as stream:
        stream.write("\n### " + label + "\n" + " ".join(map(str, args)) + "\n")
        stream.flush()
        result = subprocess.run([str(arg) for arg in args], stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        print("\n".join(log.read_text(errors="replace").splitlines()[-35:]), file=sys.stderr)
        fail(f"{label} stopped with {result.returncode}; full log: {log}")


def detach(device):
    for attempt in range(8):
        result = subprocess.run(["hdiutil", "detach", device], capture_output=True, text=True)
        if result.returncode == 0:
            return
        if result.returncode != 16 or attempt == 7:
            fail(f"Cannot detach read-only Rosetta image {device}: {result.stderr.strip()}")
        print(f"Rosetta image busy; detach retry {attempt + 1}/7", flush=True)
        time.sleep(3)


def registered_row_text(old, new_hash, path):
    lines = old.decode().splitlines()
    data = [i for i, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("#")]
    if len(data) != 1:
        fail("HAO input row has more than one data line")
    lines[data[0]] = f"{new_hash} {path}"
    lines.insert(data[0], "# Local Z790 26B131 result bound to bootstrap BootKC " + BOOTKC_SHA256)
    return ("\n".join(lines) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path.home() / "z790-hao-work")
    parser.add_argument("--bootstrap", type=Path, default=Path(
        "/Volumes/HAOIMG/z790-hao-bootstrap-26B131-cryptex-retry-1"))
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", args.attempt):
        fail("--attempt must be 1-32 lowercase letters, digits or hyphens")
    if platform.machine() != "x86_64" or command("sw_vers", "-buildVersion") != "25G429":
        fail("Run on dogansan's Intel Tahoe 25G429 host")
    if os.geteuid() == 0:
        fail("Run as the Tahoe user, without sudo")
    work = args.work.resolve(strict=True)
    hao = (work / "hao-patcher").resolve(strict=True)
    bootstrap = args.bootstrap.resolve(strict=True)
    if command("git", "-C", hao, "rev-parse", "HEAD") != HAO_COMMIT:
        fail("HAO source is not at the pinned commit")
    changed_sources = command("git", "-C", hao, "diff", "--name-only", "HEAD", "--",
        "tools/kernel-fixes", "tools/kernel-foundation", "patches/hao-opencore/src/repair_binding.py")
    if changed_sources:
        fail(f"Kernel producer source differs from pinned HAO: {changed_sources}")
    evidence = json.loads((bootstrap / "bootstrap-evidence.json").read_text())
    if (evidence.get("status"), evidence.get("target"), evidence.get("golden_build"),
            evidence.get("donor_build"), evidence.get("bootkc_sha256"),
            evidence.get("bootkc_bytes"), evidence.get("kit_json_sha256"),
            evidence.get("build_record_sha256")) != (
            "bootstrap-only; not bootable or deployable", "z790_navi21", "26B131",
            "25G342", BOOTKC_SHA256, BOOTKC_BYTES, KIT_SHA256, BUILD_RECORD_SHA256):
        fail("Bootstrap evidence differs from dogansan's reported Z790 build")
    bootkc = bootstrap / "assembly/work/BootKernelExtensions.kc"
    image = bootstrap / "assembly/target.img"
    if (bootkc.stat().st_size != BOOTKC_BYTES or digest(bootkc) != BOOTKC_SHA256
            or image.stat().st_size != 100 * (1 << 30)
            or digest(bootstrap / "kit-work/share/kit.json") != KIT_SHA256
            or digest(bootstrap / "assembly/work/build.json") != BUILD_RECORD_SHA256):
        fail("Measured bootstrap files do not match their recorded hashes and sizes")
    record = json.loads((bootstrap / "assembly/work/build.json").read_text())
    if record.get("status") != "assembled" or record.get("attached_device") is not None:
        fail("Bootstrap assembly was not complete and detached")
    kit_kdk = bootstrap / "kit-work/share/kdk"
    kdks = [p for p in kit_kdk.iterdir() if p.is_dir() and p.name.endswith("_25G342.kdk")]
    if len(kdks) != 1:
        fail("Expected exactly one staged Tahoe 25G342 KDK")
    kdk = kdks[0]
    version = plistlib.loads((kdk / "System/Library/CoreServices/SystemVersion.plist").read_bytes())
    if version.get("ProductBuildVersion") != "25G342":
        fail("Staged KDK reports a different Tahoe build")
    lock_dir = hao / "pipeline/inputs/golden/26B131"
    lock = runpy.run_path(str(hao / "pipeline/lock.py"))
    existing = lock["rows"](str(lock_dir))
    if any(Path(existing[name][1]).exists() for name in ROWS):
        fail("A kernel repair input row is already populated; inspect before running again")
    kernel = Path(lock["path"](str(lock_dir), "darwin27_kernel"))
    if digest(kernel) != KERNEL_SHA256:
        fail("Darwin 27 kernel differs from the pinned 26B131 input")
    userspace = Path(lock["path"](str(lock_dir), "golden_gate_userspace"))
    rosetta = userspace / "rosetta.dmg"
    if not rosetta.is_file():
        fail("The pinned Golden Gate userspace row has no rosetta.dmg")
    for tool in ("clang", "ld"):
        command("xcrun", "--find", tool)
    if not Path("/usr/bin/codesign").is_file():
        fail("codesign is unavailable")
    artifacts = hao / "store/artifacts"
    if artifacts.is_symlink() or not artifacts.is_dir():
        fail("HAO store/artifacts must be a real directory")
    stat = os.statvfs(artifacts)
    if stat.f_bavail * stat.f_frsize < 3 * (1 << 30):
        fail("Less than 3 GiB free in the HAO artifact store")
    output = hao / "store/artifacts" / ("z790-kernel-26B131-" + BOOTKC_SHA256[:12] + "-" + args.attempt)
    if output.exists():
        fail(f"Output exists; preserve it: {output}")
    output.mkdir(mode=0o700, parents=True)
    logfile = output / "producer.log"
    kernel_fixes = hao / "tools/kernel-fixes/kernel-fixes"
    python = sys.executable
    donors, profile = output / "kdk-donors", output / "profile"
    commpage, repairs, binding = output / "commpage", output / "repairs", output / "binding"
    selftest = output / "binding-selftest"
    mountpoint = output / "rosetta-mount"
    run_logged("Tahoe KDK Intel donors", [python, "-I", kernel_fixes, "kdk-donors",
               kdk, donors, "--build", "25G342"], logfile)
    mountpoint.mkdir()
    attached = plistlib.loads(subprocess.check_output(["hdiutil", "attach", "-readonly",
        "-nobrowse", "-owners", "on", "-mountpoint", str(mountpoint), "-plist", str(rosetta)]))
    device = attached["system-entities"][0]["dev-entry"]
    try:
        cache = mountpoint / "System/Library/dyld/dyld_shared_cache_x86_64"
        if not cache.is_file():
            fail("RosettaOS image has no x86_64 dyld cache")
        run_logged("26B131 collection profile", [python, "-I", kernel_fixes,
            "complete-profile", "--profile", hao / "tools/kernel-fixes/profiles/26B131",
            "--kernel", kernel, "--boot-kc", bootkc, "--dyld-cache", cache,
            "--donor-sandbox", donors / "Sandbox", "--donor-iosurface", donors / "IOSurface",
            "--out", profile], logfile)
        run_logged("IntelCommpage", [python, "-I", kernel_fixes, "commpage-kext",
            "--profile", profile, "--kernel", kernel, "--boot-kc", bootkc,
            "--dyld-cache", cache, "--donor-amfi", donors / "AppleMobileFileIntegrity",
            "--donor-sandbox", donors / "Sandbox", "--donor-endpoint", donors / "EndpointSecurity",
            "--out", commpage], logfile)
    finally:
        detach(device)
    run_logged("IntelCommpage signature", ["/usr/bin/codesign", "--verify", "--verbose=2",
        commpage / "IntelCommpage.kext"], logfile)
    run_logged("Z790 kernel repairs", [python, "-I", kernel_fixes, "build-repairs",
        "--capture", profile / "early-vm.json", "--boot-kc", bootkc,
        "--commpage-artifact", commpage, "--output", repairs], logfile)
    run_logged("Z790 binding profile", [python, "-I", kernel_fixes, "repair-binding",
        "profile", "--artifact", repairs, "--boot-kc", bootkc,
        "--metadata-kc", bootkc, "--abi-header", commpage / "build/commpage_abi.hpp",
        "--output", binding], logfile)
    run_logged("Z790 binding self-test", [python, "-I", kernel_fixes, "repair-binding",
        "bind", "--profile", binding / "profile.json", "--artifact", repairs,
        "--boot-kc", bootkc, "--output", selftest], logfile)
    paths = {"intel_commpage_abi": commpage / "build/commpage_abi.hpp",
             "kernel_repair_efi": repairs, "kernel_repair_binding": binding}
    old_rows = {name: (lock_dir / name).read_bytes() for name in ROWS}
    new_rows = {}
    hashes = {}
    for name, path in paths.items():
        if not path.exists() or path.is_symlink():
            fail(f"Producer did not create a real output for {name}")
        lock["source_check"](str(lock_dir), name, str(path))
        if lock["check_row"](str(lock_dir), name, str(path)):
            fail(f"HAO structural check failed for {name}")
        hashes[name] = lock["row_hash"](str(lock_dir), name, str(path))
        new_rows[name] = registered_row_text(old_rows[name], hashes[name],
                                              path.relative_to(hao).as_posix())
    (output / "original-input-rows.json").write_text(json.dumps(
        {name: old_rows[name].decode() for name in ROWS}, indent=2) + "\n")
    changed = []
    try:
        for name in ROWS:
            temp = lock_dir / ("." + name + ".z790-new")
            temp.write_bytes(new_rows[name])
            temp.replace(lock_dir / name)
            changed.append(name)
        for name in ROWS:
            actual = lock["path"](str(lock_dir), name)
            if Path(actual) != paths[name]:
                fail(f"Registered row points elsewhere: {name}")
    except BaseException:
        for name in changed:
            (lock_dir / name).write_bytes(old_rows[name])
        raise
    result = {"status": "three Z790 repair rows built and registered; not boot validated",
              "bootstrap_bootkc_sha256": BOOTKC_SHA256, "hao_commit": HAO_COMMIT,
              "row_hashes": hashes, "binding_selftest": "passed", "output": str(output)}
    (output / "repair-evidence.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2), flush=True)
    print("ADATA SU630 was not used. Final image assembly is a separate step.", flush=True)


if __name__ == "__main__":
    main()
