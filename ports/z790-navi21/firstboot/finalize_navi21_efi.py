#!/usr/bin/env python3.14
"""Finish a completed Z790 file image by retaining verbose boot in both EFIs.

HAO's generic hao-opencore post removes -v. This Z790 first-boot candidate
requires it. Only the ESP inside the named file image and its exported EFI
are edited; no physical disk or installed macOS volume is a possible target.
"""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import runpy
import subprocess
import tempfile
import time


HERE = Path(__file__).resolve().parent
GUID = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
IMAGE_SIZE = 100 * (1 << 30)


def fail(message):
    raise SystemExit(message)


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def command(*args):
    return subprocess.check_output([str(arg) for arg in args], stderr=subprocess.PIPE)


def plist(*args):
    return plistlib.loads(command(*args))


def checked_build_volume(root):
    """Require a named build folder directly on a separately mounted APFS volume."""
    if not re.fullmatch(r"z790-hao-final-26B131-[a-z0-9][a-z0-9-]*", root.name):
        fail("Expected a named Z790 final file-image folder")
    volume = root.parent
    mounts = command("/sbin/mount").decode().splitlines()
    if not any(f" on {volume} (apfs," in line for line in mounts):
        fail("Z790 final file image must be directly under a mounted APFS build volume")


def attached_whole(entities):
    """Find the image's GPT disk, excluding its second APFS virtual disk."""
    entries = [row.get("dev-entry") or "" for row in entities]
    gpt = [entry for row, entry in zip(entities, entries)
           if re.fullmatch(r"/dev/disk\d+", entry)
           and row.get("content-hint") == "GUID_partition_scheme"]
    if len(gpt) == 1 and gpt[0] + "s1" in entries:
        return gpt[0]
    if gpt:
        fail(f"Expected one GPT whole disk with its EFI slice; hdiutil returned {entries}")
    # Some Tahoe hdiutil responses omit whole-disk entries entirely. In that
    # form, all listed slices must have the same parent disk.
    candidates = {match.group(1) for entry in entries
                  if (match := re.match(r"(/dev/disk\d+)s\d+$", entry))}
    wholes = [entry for entry in entries if re.fullmatch(r"/dev/disk\d+", entry)]
    if not wholes and len(candidates) == 1 and next(iter(candidates)) + "s1" in entries:
        return candidates.pop()
    fail(f"Cannot identify one GPT image disk from hdiutil: {entries}")


def substantive_files(root):
    result = {}
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        if path.name.startswith("._") or path.name == ".DS_Store":
            continue
        if path.is_symlink():
            fail(f"Unexpected symlink in generated EFI: {relative}")
        if path.is_file():
            result[relative] = sha(path)
    return result


def detach(device):
    for attempt in range(7):
        result = subprocess.run(["/usr/bin/hdiutil", "detach", device],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return
        if attempt < 6 and (result.returncode == 16 or "Resource busy" in result.stderr):
            time.sleep(3)
            continue
        fail(f"Could not detach the file image {device}: {result.stderr.strip()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final-root", required=True, type=Path)
    parser.add_argument("--apply", action="store_true", required=True)
    args = parser.parse_args()
    if os.geteuid() != 0 or platform.machine() != "x86_64" or command(
            "/usr/bin/sw_vers", "-buildVersion").decode().strip() != "25G429":
        fail("Run with sudo on dogansan's Intel Tahoe 25G429 host")
    root = args.final_root.resolve(strict=True)
    checked_build_volume(root)
    evidence_path = root / "final-evidence.json"
    if evidence_path.exists():
        fail("Final evidence already exists; preserve the completed image")
    assembly = root / "assembly"
    work = assembly / "work"
    image = assembly / "target.img"
    kit = root / "kit-work/share"
    record = root / "record"
    manifest_path = work / "boot-efi/manifest.json"
    export = work / "boot-efi/payload"
    exported_config = export / "EFI/OC/config.plist"
    build = json.loads((work / "build.json").read_text())
    manifest = json.loads(manifest_path.read_text())
    if (image.is_symlink() or not image.is_file() or
            build.get("status") != "assembled" or build.get("attached_device") is not None
            or build.get("configuration", {}).get("image") != str(image)
            or "disk" in build.get("configuration", {}) or image.stat().st_size != IMAGE_SIZE):
        fail("The named build is not a completed, detached 100 GiB file image")
    if (manifest.get("schema") != 1 or manifest.get("kind") != "hao-prepared-efi"
            or manifest.get("os_build") != "26B131"
            or manifest.get("kernel_repairs_applied") is not True
            or manifest.get("kernel_collection_sha256") != sha(work / "BootKernelExtensions.kc")):
        fail("Exported EFI is not bound to the completed Z790 BootKC")
    exported_files = substantive_files(export)
    if exported_files != {name: digest for name, digest in manifest.get("files", {}).items()
                          if not Path(name).name.startswith("._") and Path(name).name != ".DS_Store"}:
        fail("Exported EFI differs from its HAO manifest")
    original_config = exported_config.read_bytes()
    parsed = plistlib.loads(original_config)
    boot_args = parsed["NVRAM"]["Add"][GUID]["boot-args"]
    tokens = boot_args.split()
    if (tokens.count("-crypt_force_avx") != 1 or tokens.count("-v") not in (0, 1)
            or tokens.count("agdpmod=pikera") != 1 or "-radvesa" in tokens):
        fail("The completed EFI has unexpected GPU boot arguments")
    if not (export / "EFI/OC/Kexts/CryptexFixup.kext").is_dir():
        fail("CryptexFixup is missing from the completed EFI")
    old_v_count = tokens.count("-v")
    updated = copy.deepcopy(parsed)
    if old_v_count == 0:
        updated["NVRAM"]["Add"][GUID]["boot-args"] = boot_args.rstrip() + " -v"
    updated_bytes = plistlib.dumps(updated, fmt=plistlib.FMT_XML, sort_keys=False)
    check = runpy.run_path(str(HERE / "check_cryptex_efi.py"))["check"]
    validator = kit / "oclp/payloads/OpenCore/ocvalidate"
    if not validator.is_file():
        fail("OpenCore 1.0.5 validator is missing from the completed kit")
    with tempfile.TemporaryDirectory(prefix="efi-finalize-check-", dir=root) as temporary:
        candidate = Path(temporary) / "config.plist"
        candidate.write_bytes(updated_bytes)
        subprocess.run([str(validator), str(candidate)], check=True)
    mnt = root / "efi-finalize-mnt"
    if mnt.exists():
        fail("An earlier image mount folder exists; inspect it before continuing")
    mnt.mkdir(mode=0o700)
    whole = None
    mounted = False
    written = False
    original_manifest = manifest_path.read_bytes()
    try:
        attached = plist("/usr/bin/hdiutil", "attach", "-imagekey",
                         "diskimage-class=CRawDiskImage", "-nomount", "-plist", image)
        whole = attached_whole(attached.get("system-entities", []))
        esp = whole + "s1"
        info = plist("/usr/sbin/diskutil", "info", "-plist", esp)
        if (info.get("ParentWholeDisk") != Path(whole).name or info.get("Content") != "EFI"
                or not 200_000_000 <= info.get("TotalSize", 0) <= 220_000_000):
            fail("Attached image does not have the expected EFI partition")
        # Match HAO's assembler: DiskArbitration/FSKit can time out on this
        # fresh FAT ESP, while the direct mount path works on the same image.
        command("/sbin/mount_msdos", "-o", "nobrowse", esp, mnt)
        mounted = True
        image_config = mnt / "EFI/OC/config.plist"
        if (substantive_files(mnt / "EFI") != substantive_files(export / "EFI")
                or image_config.read_bytes() != original_config):
            fail("File-image EFI is not byte-identical to HAO's exported EFI")
        if old_v_count == 0:
            written = True
            image_config.write_bytes(updated_bytes)
            exported_config.write_bytes(updated_bytes)
            manifest["files"]["EFI/OC/config.plist"] = sha(exported_config)
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        if substantive_files(mnt / "EFI") != substantive_files(export / "EFI"):
            fail("File-image EFI differs from the corrected exported EFI")
        check(export)
        check(mnt)
        command("/usr/sbin/diskutil", "unmount", mnt)
        mounted = False
        detach(whole)
        whole = None
    except BaseException:
        if written and mounted:
            exported_config.write_bytes(original_config)
            manifest_path.write_bytes(original_manifest)
            image_config.write_bytes(original_config)
        raise
    finally:
        if mounted:
            result = subprocess.run(["/usr/sbin/diskutil", "unmount", str(mnt)],
                                    capture_output=True, text=True)
            if result.returncode:
                fail(f"Image ESP remains mounted at {mnt}; unmount it before retrying")
        if whole:
            detach(whole)
        mnt.rmdir()
    final = runpy.run_path(str(HERE / "build_z790_final.py"))
    evidence = final["verify_final"](assembly, kit, record)
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n")
    evidence_path.chmod(0o644)
    print("Final Z790 image and both EFI copies verified; no physical disk written.", flush=True)
    print(json.dumps({"status": "Z790_FINALIZED_FILE_IMAGE", "image_sha256": evidence["image_sha256"],
                      "efi_config_sha256": evidence["efi_config_sha256"],
                      "efi_manifest_sha256": evidence["efi_manifest_sha256"],
                      "verbose_argument_added": old_v_count == 0}, indent=2), flush=True)


if __name__ == "__main__":
    main()
