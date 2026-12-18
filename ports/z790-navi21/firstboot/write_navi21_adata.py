#!/usr/bin/env python3.14
"""Guarded whole-disk transfer of the audited Navi 21 image to ADATA SU630.

This erases the entire dedicated 240.1 GB ADATA disk, including its earlier
Golden Gate test installation. It never uses a fixed diskN and re-runs the
read-only image, backup, EFI, serial and source-disk checks before writing.
"""

import argparse
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import time


HERE = Path(__file__).resolve().parent
CHECK = runpy.run_path(str(HERE / "inspect_navi21_adata.py"))
# Reuse the previously exercised GPT geometry, streaming and EFI comparison
# routines. The historical final-3 writer's main remains disabled.
TRANSFER = runpy.run_path(str(HERE / "write_adata.py"))
EVIDENCE = CHECK["EVIDENCE"]
BACKUP = CHECK["BACKUP"]
IMAGE_SHA256 = CHECK["IMAGE_SHA256"]
IMAGE_BYTES = CHECK["IMAGE_BYTES"]
TARGET_BYTES = CHECK["TARGET_BYTES"]
SECTOR = 512


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def command(*args):
    return subprocess.check_output([str(arg) for arg in args], stderr=subprocess.STDOUT)


def current_target(device, serial_hash, tree):
    info = CHECK["OLD"]["disk_info"](device)
    require(info.get("DeviceIdentifier") == device and info.get("WholeDisk") is True
            and info.get("Internal") is True and info.get("VirtualOrPhysical") == "Physical"
            and info.get("BusProtocol") == "SATA" and info.get("MediaName") == "ADATA SU630"
            and info.get("TotalSize") == TARGET_BYTES and info.get("DeviceBlockSize") == SECTOR
            and (info.get("DeviceTreePath") or info.get("IORegistryEntryName")) == tree
            and CHECK["OLD"]["serial_fingerprint"]() == serial_hash,
            "ADATA hardware identity changed; refusing physical write")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", required=True)
    parser.add_argument("--erase", choices=["ADATA-SU630"], required=True)
    parser.add_argument("--target-serial-sha256", required=True)
    args = parser.parse_args()
    require(os.geteuid() == 0, "Run the guarded transfer with sudo on Tahoe")
    require(re.fullmatch(r"[0-9a-f]{64}", args.target_serial_sha256),
            "Expected the full ADATA serial fingerprint from the read-only preflight")
    print("Rechecking the exact Navi 21 image, EFI, audit, ADATA and backup before erasing...",
          flush=True)
    report = CHECK["inspect"](allow_root=True)
    require(report["target_serial_sha256"] == args.target_serial_sha256
            and report["image_sha256"] == IMAGE_SHA256
            and report["prior_partition_count"] == 2,
            "Preflight report does not match the requested ADATA transfer")
    print(json.dumps(report, indent=2), flush=True)
    device = report["target_this_boot"]
    info = CHECK["OLD"]["disk_info"](device)
    tree = info.get("DeviceTreePath") or info.get("IORegistryEntryName")
    require(tree, "ADATA has no stable device-tree identity")
    image = Path(json.loads(EVIDENCE.read_text())["image_path"]).resolve(strict=True)
    expected_efi = Path(json.loads(EVIDENCE.read_text())["efi_path"]).resolve(strict=True)
    require(image.is_file() and image.stat().st_size == IMAGE_BYTES
            and expected_efi == image.parent / "work/boot-efi/payload/EFI"
            and BACKUP.is_file(), "The final image, EFI or verified backup is absent")
    old_last = IMAGE_BYTES // SECTOR - 1
    new_last = TARGET_BYTES // SECTOR - 1
    source_stat = image.stat()
    with image.open("rb") as source:
        table = TRANSFER["read_gpt"](source.fileno(), old_last)
        current_target(device, args.target_serial_sha256, tree)
        print(f"Erasing both partitions of the dedicated {TARGET_BYTES}-byte ADATA SU630 ({device}).",
              flush=True)
        print(command("/usr/sbin/diskutil", "unmountDisk", f"/dev/{device}").decode(),
              end="", flush=True)
        current_target(device, args.target_serial_sha256, tree)
        raw_path = f"/dev/r{device}"
        disk = os.open(raw_path, os.O_RDWR | os.O_EXCL)
        try:
            raw = os.fstat(disk)
            require(stat.S_ISCHR(raw.st_mode) and raw.st_rdev == os.stat(raw_path).st_rdev,
                    "Opened target is not the selected raw physical disk")
            written_hash = TRANSFER["stream_source"](source.fileno(), disk)
            os.fsync(disk)
            require(written_hash == IMAGE_SHA256, "Written source image hash differs; do not boot")
            require(os.fstat(source.fileno()).st_mtime_ns == source_stat.st_mtime_ns
                    and image.stat().st_mtime_ns == source_stat.st_mtime_ns,
                    "Source image changed during transfer; do not boot")
            require(TRANSFER["stream_readback"](disk) == IMAGE_SHA256,
                    "Physical readback differs from the audited image; do not boot")
            current_target(device, args.target_serial_sha256, tree)
            TRANSFER["relocate_gpt"](disk, table, old_last, new_last)
        finally:
            os.close(disk)
    current_target(device, args.target_serial_sha256, tree)
    print(command("/usr/sbin/diskutil", "list", f"/dev/{device}").decode(),
          end="", flush=True)
    partitions_ready = False
    for _ in range(12):
        try:
            rows = [CHECK["plist"]("/usr/sbin/diskutil", "info", "-plist", f"{device}s{n}")
                    for n in (1, 2)]
            partitions_ready = all(row.get("ParentWholeDisk") == device
                                   and str(row.get("DiskUUID") or "").upper() == table[3][n - 1]["uuid"]
                                   for n, row in enumerate(rows, 1))
            if partitions_ready:
                break
        except (KeyError, ValueError, subprocess.CalledProcessError):
            pass
        time.sleep(2)
    require(partitions_ready, "New ADATA partitions have not appeared yet; do not boot")
    print(command("/usr/sbin/diskutil", "verifyDisk", f"/dev/{device}").decode(),
          end="", flush=True)
    print(command("/usr/sbin/diskutil", "apfs", "resizeContainer", f"{device}s2", "0").decode(),
          end="", flush=True)
    print(command("/usr/sbin/diskutil", "verifyDisk", f"/dev/{device}").decode(),
          end="", flush=True)
    capacity = TRANSFER["grown_container_bytes"](device)
    TRANSFER["installed_efi"](device, expected_efi)
    current_target(device, args.target_serial_sha256, tree)
    print(json.dumps({
        "status": "NAVI21_ADATA_TRANSFER_COMPLETE; physical boot not tested",
        "target_this_boot": device,
        "target_model": "ADATA SU630",
        "target_serial_sha256": args.target_serial_sha256,
        "image_sha256": IMAGE_SHA256,
        "image_bytes": IMAGE_BYTES,
        "gpt_relocated_to_bytes": TARGET_BYTES,
        "apfs_capacity_bytes": capacity,
        "installed_efi": "byte-identical to audited Navi 21 image EFI",
        "efi_config_sha256": report["efi_config_sha256"],
        "overlay_manifest_sha256": report["overlay_manifest_sha256"],
    }, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"NAVI21 ADATA TRANSFER STOPPED: {error}")
