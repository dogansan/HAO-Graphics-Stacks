#!/usr/bin/env python3
"""Read-only preflight for dogansan's Z790 26B131 image and ADATA SU630.

Run on the Tahoe build host. This tool has no disk-write or mount operation.
It prints a redacted report; the ADATA serial is represented by its SHA-256.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys

EXPECTED_EVIDENCE_SHA256 = "9ff0dbb35f12c6a6e008167a9b1632298e9de3dbf9fbc9b93c82fc96847469ba"
EXPECTED_IMAGE_SHA256 = "0bfe999144168dcbf3dff14daf260c9aaf0ef4cc32c68d8679eeb6020e9aacc6"
EXPECTED_BACKUP_SHA256 = "2b288463092997a7eca5d9dc86705705c10367b8d824b5bf03212b6ad24bf727"
TARGET_BYTES = 240057409536
IMAGE_BYTES = 100 * (1 << 30)
BACKUP_DEFAULT = Path("/Volumes/HAOBUILD/adata-su630-backup/adata-su630-240gb.img.gz")
REPORT_DEFAULT = Path("/Volumes/HAOIMG/z790-hao-final-26B131-final-3/final-evidence.json")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def output(*args):
    return subprocess.check_output(args, stderr=subprocess.PIPE)


def plist(*args):
    return plistlib.loads(output(*args))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def serial_fingerprint():
    sata = json.loads(output("/usr/sbin/system_profiler", "-json", "SPSerialATADataType"))
    matches = [row["device_serial"].strip() for row in walk(sata)
               if isinstance(row.get("device_model"), str)
               and row["device_model"].strip() == "ADATA SU630"
               and isinstance(row.get("device_serial"), str)
               and row["device_serial"].strip()]
    require(len(matches) == 1, "Expected exactly one ADATA SU630 SATA serial in System Profiler")
    return hashlib.sha256(matches[0].encode()).hexdigest()


def disk_info(device):
    return plist("/usr/sbin/diskutil", "info", "-plist", device)


def target():
    listed = plist("/usr/sbin/diskutil", "list", "-plist")
    candidates = []
    for row in listed.get("AllDisksAndPartitions", []):
        device = row.get("DeviceIdentifier", "")
        if not re.fullmatch(r"disk\d+", device):
            continue
        info = disk_info(device)
        if info.get("MediaName") == "ADATA SU630":
            candidates.append((device, info, row))
    require(len(candidates) == 1, "Expected exactly one whole ADATA SU630 disk")
    device, info, row = candidates[0]
    require(info.get("WholeDisk") is True and info.get("Internal") is True
            and info.get("VirtualOrPhysical") == "Physical"
            and info.get("BusProtocol") == "SATA"
            and info.get("TotalSize") == TARGET_BYTES
            and info.get("DeviceBlockSize") == 512,
            "ADATA model, physical bus, capacity or sector size differs")
    parts = row.get("Partitions", [])
    names = [p.get("VolumeName") or p.get("Content") or "" for p in parts]
    require(len(parts) == 6 and any("KODI" in name for name in names)
            and any("Ubuntu" in name for name in names),
            "ADATA prior partition layout differs from the reported backup source")
    return device, info, parts


def physical_stores(path, apfs):
    lines = output("/bin/df", "-P", str(path)).decode().splitlines()
    require(len(lines) == 2, f"Could not identify the mounted volume for {path}")
    mounted = lines[1].split()[0]
    require(re.fullmatch(r"/dev/disk\d+(?:s\d+)+", mounted),
            f"Unexpected mounted device for {path}: {mounted}")
    info = disk_info(mounted)
    device = info.get("DeviceIdentifier")
    device_names = {device}
    if device and re.fullmatch(r"disk\d+(?:s\d+){2,}", device):
        device_names.add(device.rsplit("s", 1)[0])  # APFS boot snapshot -> parent volume
    for container in apfs.get("Containers", []):
        refs = {container.get("ContainerReference")}
        refs.update(v.get("DeviceIdentifier") for v in container.get("Volumes", []))
        container_ref = info.get("APFSContainerReference")
        if (device_names & refs) or (container_ref and container_ref in refs):
            stores = set()
            for entry in container.get("PhysicalStores", []):
                match = re.fullmatch(r"(disk\d+)s\d+", entry.get("DeviceIdentifier", ""))
                if match:
                    stores.add(match.group(1))
            return stores
    require(info.get("VirtualOrPhysical") == "Physical"
            and not (info.get("APFSContainerReference") or info.get("APFSVolumeUUID")),
            f"Could not resolve APFS physical stores for {path}")
    parent = info.get("ParentWholeDisk")
    if parent and re.fullmatch(r"disk\d+", parent) and parent != device:
        return {parent}
    return set()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=REPORT_DEFAULT)
    parser.add_argument("--backup", type=Path, default=BACKUP_DEFAULT)
    args = parser.parse_args()
    require(os.geteuid() != 0, "Run as the regular Tahoe user; sudo is unnecessary")
    require(output("/usr/bin/sw_vers", "-buildVersion").decode().strip() == "25G429",
            "Expected dogansan's Tahoe 25G429 build host")
    evidence_path = args.evidence.resolve(strict=True)
    backup = args.backup.resolve(strict=True)
    require(sha256(evidence_path) == EXPECTED_EVIDENCE_SHA256,
            "Final evidence file differs from the received original")
    evidence = json.loads(evidence_path.read_text())
    require((evidence.get("status"), evidence.get("target"), evidence.get("golden_build"),
             evidence.get("donor_build"), evidence.get("image_bytes"),
             evidence.get("image_sha256")) ==
            ("file-backed final image assembled and EFI bound; physical boot not tested",
             "z790_navi21", "26B131", "25G342", IMAGE_BYTES, EXPECTED_IMAGE_SHA256),
            "Final evidence fields differ from the received record")
    image = Path(evidence["image_path"]).resolve(strict=True)
    build_root = image.parent
    work = build_root / "work"
    companion_files = {
        "kit_json_sha256": build_root.parent / "kit-work/share/kit.json",
        "bootkc_sha256": work / "BootKernelExtensions.kc",
        "binder_record_sha256": work / "post/hao-opencore/kc-binder.json",
        "efi_manifest_sha256": work / "boot-efi/manifest.json",
        "efi_config_sha256": work / "boot-efi/payload/EFI/OC/config.plist",
        "build_record_sha256": work / "build.json",
    }
    for field, file in companion_files.items():
        require(file.is_file() and sha256(file) == evidence.get(field),
                f"Final build companion differs: {field}")
    require(Path(evidence["efi_path"]).resolve(strict=True) ==
            (work / "boot-efi/payload/EFI").resolve(strict=True),
            "Final EFI path differs from the checked build")
    manifest = json.loads(companion_files["efi_manifest_sha256"].read_text())
    efi_root = work / "boot-efi/payload"
    files = manifest.get("files")
    require(manifest.get("schema") == 1 and manifest.get("kind") == "hao-prepared-efi"
            and manifest.get("kernel_collection_sha256") == evidence["bootkc_sha256"]
            and isinstance(files, dict) and bool(files),
            "Final EFI manifest differs from the checked BootKC")
    for name, digest in files.items():
        file = efi_root / name
        require(not Path(name).is_absolute() and ".." not in Path(name).parts
                and file.is_file() and not file.is_symlink() and sha256(file) == digest,
                f"Final EFI file differs from its manifest: {name}")
    require(not any(file.is_file() and file.relative_to(efi_root).as_posix() not in files
                    for file in efi_root.rglob("*")),
            "Final EFI has files absent from its manifest")
    require(image.is_file() and image.stat().st_size == IMAGE_BYTES, "Final image is absent or wrong size")
    require(backup.is_file(), "ADATA backup archive is absent")
    device, info, parts = target()
    serial_hash = serial_fingerprint()
    apfs = plist("/usr/sbin/diskutil", "apfs", "list", "-plist")
    sources = {"running_system": Path("/"), "image": image, "final_efi": efi_root,
               "evidence": evidence_path, "backup": backup}
    stores = {name: sorted(physical_stores(path, apfs)) for name, path in sources.items()}
    require(all(stores.values()), "Could not resolve every source to a physical disk")
    require(all(device not in disks for disks in stores.values()),
            "The ADATA contains the running system, image or backup")
    require(sha256(image) == EXPECTED_IMAGE_SHA256, "Actual 100 GiB image hash differs")
    require(sha256(backup) == EXPECTED_BACKUP_SHA256, "ADATA backup hash differs")
    current = disk_info(device)
    identity_path = info.get("DeviceTreePath") or info.get("IORegistryEntryName")
    require(current.get("MediaName") == info.get("MediaName")
            and current.get("TotalSize") == info.get("TotalSize")
            and identity_path
            and (current.get("DeviceTreePath") or current.get("IORegistryEntryName")) == identity_path,
            "ADATA identity changed during the read-only inspection")
    print(json.dumps({
        "status": "READ-ONLY PREFLIGHT PASSED; NO DISK WRITTEN",
        "target_this_boot": device,
        "target_model": info["MediaName"],
        "target_bytes": TARGET_BYTES,
        "target_serial_sha256": serial_hash,
        "prior_partition_count": len(parts),
        "source_physical_disks": stores,
        "evidence_sha256": EXPECTED_EVIDENCE_SHA256,
        "image_bytes": IMAGE_BYTES,
        "image_sha256": EXPECTED_IMAGE_SHA256,
        "backup_sha256": EXPECTED_BACKUP_SHA256,
        "backup_integrity": "hash matches the previously reported gzip-tested archive",
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"READ-ONLY PREFLIGHT STOPPED: {error}")
