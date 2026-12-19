#!/usr/bin/env python3
"""Build an offline X6000 userspace candidate from owner-supplied Tahoe files.

No installed system, kernel collection, EFI or boot disk is modified.
The output contains Apple-derived files and must remain local.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import shutil
import struct
import subprocess
import sys
import tempfile


EXT = Path("System/Library/Extensions")
BUNDLES = (
    "AMDRadeonX6000MTLDriver.bundle",
    "AMDRadeonX6000Shared.bundle",
    "AMDShared.bundle",
    "AMDRadeonX6000GLDriver.bundle",
    "AMDRadeonVADriver2.bundle",
)
CACHE_IMAGES = (
    "AMDRadeonX6000MTLDriver.bundle/Contents/MacOS/AMDRadeonX6000MTLDriver",
    "AMDRadeonX6000Shared.bundle/Contents/MacOS/AMDRadeonX6000Shared",
    "AMDRadeonX6000GLDriver.bundle/Contents/MacOS/ATIRadeonX6000SCLib.dylib",
    "AMDRadeonVADriver2.bundle/Contents/MacOS/AMDRadeonVADriver2",
)
# A complete 25G342 installer tree contains AMDShared's bundle metadata and
# resources, but its four x86_64h executables may be stored only in the OS
# dyld cache. The X299 extensions role happened to contain them already;
# the Z790 donor tree does not. Fill only missing images from the same cache.
AMD_SHARED_CACHE_IMAGES = (
    "AMDShared.bundle/Contents/MacOS/AMDShared",
    "AMDShared.bundle/Contents/PlugIns/libAMDIL902.dylib",
    "AMDShared.bundle/Contents/PlugIns/libGCNASM.dylib",
    "AMDShared.bundle/Contents/PlugIns/libSC.dylib",
)
AMD_SHARED_INFO_SHA256 = "9c5293208f84a97c4be61e20d5881d215dd11fc33c8f6c5509e8df35c5bd1778"
EXTRACTOR_SHA256 = "f6c2f712537de58134dcdfb8d8c26362988a5252defa377b8de5a63dd8439af6"
CHECKER_SHA256 = "78af1bf42a3e266d3f78c3475def4757cf6e62929062809711569158fe1701c8"


def sha(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def run(*args: object) -> subprocess.CompletedProcess:
    command = [str(x) for x in args]
    try:
        return subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or "no command output").strip()
        raise RuntimeError(f"{' '.join(command)}: {detail}") from error


def sign(path: Path) -> None:
    run("/usr/bin/codesign", "--force", "--sign", "-", "--timestamp=none", path)
    run("/usr/bin/codesign", "--verify", "--strict", path)


def set_x86_64_subtype(path: Path) -> None:
    if not path.is_file():
        raise ValueError(f"missing Tahoe executable for subtype correction: {path}")
    data = bytearray(path.read_bytes())
    if len(data) < 12 or struct.unpack_from("<III", data) != (0xFEEDFACF, 0x01000007, 8):
        raise ValueError(f"expected an x86_64h Tahoe executable: {path}")
    struct.pack_into("<I", data, 8, 3)
    path.write_bytes(data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donor-extensions", required=True, type=Path,
                        help="owner's Tahoe System/Library/Extensions donor tree")
    parser.add_argument("--amdshared-template", type=Path,
                        help="AMDShared.bundle from the same complete 25G342 installer tree, if absent from the donor extensions role")
    parser.add_argument("--cache", required=True, type=Path,
                        help="directory holding dyld_shared_cache_x86_64h and SystemVersion.plist")
    parser.add_argument("--extractor", required=True, type=Path,
                        help="pinned HAO tools/cache-dylib/cache_dylib.py")
    parser.add_argument("--python", required=True, type=Path,
                        help="local Python 3.12 or newer for the pinned extractor")
    parser.add_argument("--out", required=True, type=Path,
                        help="new local output directory; must not exist")
    parser.add_argument("--gpu", choices=("navi21-73bf", "navi23-73ff"),
                        default="navi21-73bf",
                        help="Navi 23 is an untested X6000 userspace candidate; default preserves the tested Navi 21 manifest")
    args = parser.parse_args()
    source, cache, out = args.donor_extensions, args.cache, args.out
    checker = args.extractor.with_name("check.py")
    if out.exists() or out.is_symlink():
        parser.error("output already exists")
    resolved_out = out.resolve()
    protected_paths = [Path("/System"), Path("/Library"), Path("/usr"),
                       Path("/bin"), Path("/sbin"), source.resolve(), cache.resolve()]
    if args.amdshared_template:
        protected_paths.append(args.amdshared_template.resolve())
    if any(resolved_out.is_relative_to(protected) for protected in protected_paths):
        parser.error("output must be outside installed system and donor inputs")
    if not source.is_dir() or not (cache / "dyld_shared_cache_x86_64h").is_file():
        parser.error("missing Tahoe donor extensions or x86_64h cache")
    try:
        build = plistlib.loads((cache / "SystemVersion.plist").read_bytes())["ProductBuildVersion"]
        if build != "25G342":
            raise ValueError(f"expected Tahoe 25G342 cache, found {build}")
        if sha(args.extractor) != EXTRACTOR_SHA256 or sha(checker) != CHECKER_SHA256:
            raise ValueError("extractor/checker differ from the pinned HAO tools")
        if sys.version_info < (3, 11):
            raise ValueError("run this wrapper with Python 3.11 or newer")
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".navi21-overlay-", dir=out.parent) as temp:
            stage = Path(temp) / "overlay"
            root = stage / EXT
            reports = stage / "extraction-reports"
            reports.mkdir(parents=True)
            amdshared_source = "donor-extensions"
            for bundle in BUNDLES:
                original = source / bundle
                if bundle == "AMDShared.bundle" and not (original / "Contents/Info.plist").is_file():
                    if not args.amdshared_template:
                        raise ValueError("AMDShared bundle shell is absent; pass --amdshared-template with the bundle from the same complete 25G342 installer tree")
                    original = args.amdshared_template
                    amdshared_source = "separate-25G342-installer-template"
                if not (original / "Contents/Info.plist").is_file():
                    raise ValueError(f"missing donor bundle: {bundle}")
                if bundle == "AMDShared.bundle" and sha(original / "Contents/Info.plist") != AMD_SHARED_INFO_SHA256:
                    raise ValueError("AMDShared bundle metadata differs from the pinned 25G342 donor")
                if any(p.is_symlink() for p in original.rglob("*")):
                    raise ValueError(f"unexpected symlink in donor bundle: {bundle}")
                shutil.copytree(original, root / bundle,
                                ignore=shutil.ignore_patterns("_CodeSignature"))
            extracted = {}
            for relative in CACHE_IMAGES + AMD_SHARED_CACHE_IMAGES:
                destination = root / relative
                if destination.exists():
                    if relative in CACHE_IMAGES:
                        raise ValueError(f"expected cache-only image already exists: {relative}")
                    continue
                report = reports / (destination.name + ".json")
                run(args.python, "-I", args.extractor, "extract", cache, "x86_64h",
                    "/" + str(EXT / relative), destination, "--report", report)
                checked = subprocess.run(
                    [str(args.python), str(checker), str(destination), str(report)],
                    capture_output=True, text=True,
                )
                if not checked.stdout:
                    raise ValueError(f"no structural check for {relative}: {checked.stderr}")
                result = json.loads(checked.stdout)
                unexpected = [error for error in result["errors"]
                              if not error.startswith("instruction Ivy Bridge lacks:")]
                if unexpected:
                    raise ValueError(f"structural check failed for {relative}: {unexpected[:3]}")
                extracted[relative] = {
                    "sha256_unsigned": sha(destination),
                    "ivy_bridge_warnings": len(result["errors"]),
                    "decoding_artifacts": len(result["decoding_artifacts"]),
                }
            subtype_rewrites = (
                "AMDRadeonX6000GLDriver.bundle/Contents/MacOS/AMDRadeonX6000GLDriver",
                "AMDShared.bundle/Contents/PlugIns/libAMDNTPlugin.dylib",
            )
            for relative in subtype_rewrites:
                set_x86_64_subtype(root / relative)
            files = {}
            for bundle in BUNDLES:
                bundle_path = root / bundle
                main_name = plistlib.loads((bundle_path / "Contents/Info.plist").read_bytes())["CFBundleExecutable"]
                main = bundle_path / "Contents/MacOS" / main_name
                machos = []
                for path in bundle_path.rglob("*"):
                    if path.is_file():
                        with path.open("rb") as source_file:
                            magic = source_file.read(4)
                        if magic == b"\xcf\xfa\xed\xfe":
                            machos.append(path)
                if main not in machos:
                    raise ValueError(f"missing Mach-O bundle executable: {main}")
                # codesign treats Contents/MacOS/<CFBundleExecutable> as a
                # bundle entry point and verifies nested code while signing
                # it. Freshly extracted plug-ins must therefore be signed
                # before the main executable, regardless of rglob order.
                machos.remove(main)
                for path in sorted(machos, key=lambda p: (-len(p.parts), str(p))) + [main]:
                    sign(path)
                    files[str(path.relative_to(stage))] = None
                sign(bundle_path)
                run("/usr/bin/codesign", "--verify", "--deep", "--strict", bundle_path)
            # Signing the outer bundle can rewrite its main executable's
            # signature. Record the hashes of the final bytes, not the
            # intermediate signatures from the inner-file pass.
            files = {relative: sha(stage / relative) for relative in files}
            amd_dependencies = set()
            missing_dependencies = set()
            for relative in files:
                linked = run("/usr/bin/otool", "-L", stage / relative).stdout
                for line in linked.splitlines()[1:]:
                    dependency = line.strip().split(" (compatibility version", 1)[0]
                    if dependency.startswith("/System/Library/Extensions/AMD") or \
                       dependency.startswith("/System/Library/Extensions/ATI"):
                        amd_dependencies.add(dependency)
                        if not (stage / dependency.lstrip("/")).is_file():
                            missing_dependencies.add(dependency)
            if missing_dependencies:
                raise ValueError("missing AMD userspace dependencies: " +
                                 ", ".join(sorted(missing_dependencies)))
            manifest = {
                "status": "offline-candidate-only",
                "target": ("HAO Golden Gate 26B131, Navi 23 1002:73ff"
                           if args.gpu == "navi23-73ff" else
                           "HAO Golden Gate 26B131, Navi 21 1002:73bf"),
                "donor": "Tahoe 25G342",
                "scope": "userspace overlay; no installation, kernel link, display or Metal proof",
                "extractor_sha256": EXTRACTOR_SHA256,
                "checker_sha256": CHECKER_SHA256,
                "amdshared_shell_info_sha256": AMD_SHARED_INFO_SHA256,
                "amdshared_shell_source": amdshared_source,
                "extracted": extracted,
                "x86_64h_to_x86_64_subtype_rewrites": list(subtype_rewrites),
                "signed_files_sha256": files,
                "amd_extension_dependencies_present": sorted(amd_dependencies),
            }
            (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
            stage.rename(out)
        print(f"Built offline {args.gpu} X6000 userspace candidate: {out}")
        print("No installed system, EFI or kernel collection was changed.")
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError,
            plistlib.InvalidFileException, json.JSONDecodeError) as error:
        parser.exit(1, f"FAIL: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
