#!/usr/bin/env python3
"""Read-only inventory of a mounted Golden Gate System and Navi 21 overlay.

This compares files; it cannot establish that the driver loads or renders.
It never mounts, signs, patches, or writes to the inspected System volume.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys


EXT = Path("System/Library/Extensions")
COMPILER = Path("System/Library/PrivateFrameworks/GPUCompiler.framework/Versions/32023/Libraries/libGPUCompilerImplLazy.dylib")
EXPECTED_COMPILER = "f6f396f1de9da15ade127b54adc20a82a2d482e83453bc67a55e34919fb8b89b"
BUNDLES = (
    "AMDRadeonX6000MTLDriver.bundle",
    "AMDRadeonX6000Shared.bundle",
    "AMDShared.bundle",
    "AMDRadeonX6000GLDriver.bundle",
    "AMDRadeonVADriver2.bundle",
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def file_record(path):
    if path.is_symlink():
        return {"status": "symlink (not followed)"}
    if not path.is_file():
        return {"status": "missing"}
    return {"status": "present", "bytes": path.stat().st_size, "sha256": sha256(path)}


def audit(root, overlay):
    if not root.is_dir():
        raise ValueError(f"System root is not a directory: {root}")
    system_version = root / "System/Library/CoreServices/SystemVersion.plist"
    if not system_version.is_file():
        raise ValueError(f"No SystemVersion.plist at System root: {root}")
    result = {
        "scope": "read-only file inventory; no driver-load, display, or boot proof",
        "root": str(root),
        "system_version": file_record(system_version),
        "gpu_compiler_lazy": file_record(root / COMPILER),
        "golden_gate_compiler_match": False,
        "bundle_directories": {name: (root / EXT / name).is_dir() for name in BUNDLES},
    }
    result["golden_gate_compiler_match"] = (
        result["gpu_compiler_lazy"].get("sha256") == EXPECTED_COMPILER
    )
    if overlay is None:
        return result
    manifest_path = overlay / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("status") != "offline-candidate-only" or manifest.get("donor") != "Tahoe 25G342":
        raise ValueError("Not the expected Tahoe 25G342 offline Navi 21 candidate")
    expected = manifest.get("signed_files_sha256")
    if not isinstance(expected, dict) or not expected:
        raise ValueError("Overlay has no signed-file inventory")
    comparisons = {}
    for relative, digest in sorted(expected.items()):
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts or path.parts[:3] != EXT.parts:
            raise ValueError(f"Unsafe overlay file path: {relative}")
        if path.parts[3] not in BUNDLES or not isinstance(digest, str) or len(digest) != 64:
            raise ValueError(f"Invalid overlay inventory entry: {relative}")
        candidate = file_record(overlay / path)
        if candidate.get("sha256") != digest:
            raise ValueError(f"Overlay file differs from its manifest: {relative}")
        installed = file_record(root / path)
        comparisons[relative] = {
            "candidate_sha256": digest,
            "installed": installed,
            "exact_match": installed.get("sha256") == digest,
        }
    result["overlay_manifest_sha256"] = sha256(manifest_path)
    result["overlay_executable_comparison"] = comparisons
    result["all_listed_executables_match"] = all(row["exact_match"] for row in comparisons.values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--system-root", required=True, type=Path,
                        help="mounted Golden Gate System root; never mounted or edited by this tool")
    parser.add_argument("--overlay", type=Path, help="optional local navi21_overlay.py output")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.system_root, args.overlay), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, IndexError, json.JSONDecodeError) as error:
        parser.exit(1, f"AUDIT FAILED: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
