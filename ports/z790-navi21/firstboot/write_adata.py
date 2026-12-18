#!/usr/bin/env python3
"""Historical final-3 ADATA writer; disabled after the failed GPU boot.

This command destroys every existing ADATA partition. Run only after the
read-only inspect_adata_write.py reports PASS on the same Tahoe boot.
It does not use a fixed diskN or accept an arbitrary image path.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import runpy
import stat
import struct
import subprocess
import sys
import time
import uuid
import zlib

HERE = Path(__file__).resolve().parent
CHECK = runpy.run_path(str(HERE / "inspect_adata_write.py"))
EVIDENCE = Path("/Volumes/HAOIMG/z790-hao-final-26B131-final-3/final-evidence.json")
BACKUP = Path("/Volumes/HAOBUILD/adata-su630-backup/adata-su630-240gb.img.gz")
EVIDENCE_SHA256 = CHECK["EXPECTED_EVIDENCE_SHA256"]
IMAGE_SHA256 = CHECK["EXPECTED_IMAGE_SHA256"]
IMAGE_BYTES = CHECK["IMAGE_BYTES"]
TARGET_BYTES = CHECK["TARGET_BYTES"]
SECTOR = 512
BLOCK = 8 << 20
GPT = struct.Struct("<8sIIIIQQQQ16sQIII")
EFI_TYPE = uuid.UUID("C12A7328-F81F-11D2-BA4B-00A0C93EC93B").bytes_le
APFS_TYPE = uuid.UUID("7C3457EF-0000-11AA-AA11-00306543ECAC").bytes_le


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def command(*args):
    return subprocess.check_output(args, stderr=subprocess.STDOUT)


def diskutil(*args):
    return plistlib.loads(command("/usr/sbin/diskutil", *args))


def crc(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def read_gpt(fd, last_lba):
    headers, arrays = [], []
    for address in (1, last_lba):
        raw = os.pread(fd, SECTOR, address * SECTOR)
        require(len(raw) == SECTOR, "Short GPT header read")
        sig, version, length, check, reserved, current, other, first, last, guid, entries_at, count, size, entries_check = GPT.unpack_from(raw)
        require(sig == b"EFI PART" and version == 0x00010000 and length == GPT.size
                and reserved == 0 and current == address
                and other == (last_lba if address == 1 else 1)
                and first == 34 and last == last_lba - 33 and count == 128
                and size == 128 and entries_at == (2 if address == 1 else last_lba - 32),
                "Unexpected image GPT geometry")
        header = bytearray(raw[:length])
        struct.pack_into("<I", header, 16, 0)
        require(crc(header) == check, "GPT header CRC differs")
        entries = os.pread(fd, count * size, entries_at * SECTOR)
        require(len(entries) == count * size and crc(entries) == entries_check,
                "GPT partition array differs")
        headers.append(GPT.unpack_from(raw))
        arrays.append(entries)
    require(arrays[0] == arrays[1] and headers[0][9] == headers[1][9],
            "Primary and backup GPT differ")
    entries = arrays[0]
    partitions = []
    for n, wanted in enumerate((EFI_TYPE, APFS_TYPE)):
        typ, part_guid, start, end = struct.unpack_from("<16s16sQQ", entries, n * 128)
        require(typ == wanted and 34 <= start <= end <= last_lba - 33
                and (not partitions or start > partitions[-1]["end_lba"]),
                "Image must have EFI s1 and APFS s2 only")
        partitions.append({"index": n + 1, "uuid": str(uuid.UUID(bytes_le=part_guid)).upper(),
                           "start_lba": start, "end_lba": end})
    require(entries[256:] == bytes(len(entries) - 256), "Unexpected image partitions")
    mbr = os.pread(fd, SECTOR, 0)
    require(len(mbr) == SECTOR and mbr[510:512] == b"\x55\xaa"
            and mbr[450] == 0xEE and mbr[462:510] == bytes(48)
            and struct.unpack_from("<II", mbr, 454) == (1, min(last_lba, 0xFFFFFFFF)),
            "Unexpected protective MBR")
    return mbr, headers, entries, partitions


def header_at(values, current, other, last_usable, entries_at):
    adjusted = list(values)
    adjusted[3] = 0
    adjusted[5] = current
    adjusted[6] = other
    adjusted[8] = last_usable
    adjusted[10] = entries_at
    header = bytearray(GPT.pack(*adjusted).ljust(SECTOR, b"\0"))
    struct.pack_into("<I", header, 16, crc(header[:GPT.size]))
    return header


def write_at(fd, data, offset):
    remaining = memoryview(data)
    while remaining:
        count = os.pwrite(fd, remaining, offset)
        require(count > 0, "Short disk write")
        remaining = remaining[count:]
        offset += count


def relocate_gpt(fd, table, old_last, new_last):
    mbr, headers, entries, partitions = table
    protective = bytearray(mbr)
    struct.pack_into("<I", protective, 458, min(new_last, 0xFFFFFFFF))
    write_at(fd, entries, (new_last - 32) * SECTOR)
    write_at(fd, header_at(headers[1], new_last, 1, new_last - 33, new_last - 32),
             new_last * SECTOR)
    write_at(fd, header_at(headers[0], 1, new_last, new_last - 33, 2), SECTOR)
    write_at(fd, protective, 0)
    write_at(fd, bytes(33 * SECTOR), (old_last - 32) * SECTOR)
    os.fsync(fd)
    require(read_gpt(fd, new_last)[3] == partitions, "Relocated GPT verification failed")


def current_target(device, serial_hash, tree):
    info = CHECK["disk_info"](device)
    require(info.get("DeviceIdentifier") == device and info.get("WholeDisk") is True
            and info.get("Internal") is True and info.get("VirtualOrPhysical") == "Physical"
            and info.get("BusProtocol") == "SATA" and info.get("MediaName") == "ADATA SU630"
            and info.get("TotalSize") == TARGET_BYTES and info.get("DeviceBlockSize") == SECTOR
            and (info.get("DeviceTreePath") or info.get("IORegistryEntryName")) == tree
            and CHECK["serial_fingerprint"]() == serial_hash,
            "ADATA identity changed; refusing physical write")


def stream_source(source_fd, target_fd):
    digest = hashlib.sha256()
    offset = 0
    while offset < IMAGE_BYTES:
        data = os.read(source_fd, min(BLOCK, IMAGE_BYTES - offset))
        require(data, f"Image ended early at {offset}")
        write_at(target_fd, data, offset)
        digest.update(data)
        offset += len(data)
        if offset % (4 << 30) == 0 or offset == IMAGE_BYTES:
            print(f"write {offset}/{IMAGE_BYTES}", flush=True)
    return digest.hexdigest()


def stream_readback(target_fd):
    digest = hashlib.sha256()
    offset = 0
    while offset < IMAGE_BYTES:
        data = os.pread(target_fd, min(BLOCK, IMAGE_BYTES - offset), offset)
        require(data, f"Disk readback ended early at {offset}")
        digest.update(data)
        offset += len(data)
        if offset % (4 << 30) == 0 or offset == IMAGE_BYTES:
            print(f"readback {offset}/{IMAGE_BYTES}", flush=True)
    return digest.hexdigest()


def installed_efi(device, expected):
    part = f"{device}s1"
    info = diskutil("info", "-plist", part)
    require(info.get("ParentWholeDisk") == device, "EFI partition is not on the ADATA")
    if not info.get("MountPoint"):
        print(command("/usr/sbin/diskutil", "mount", part).decode(), end="", flush=True)
        info = diskutil("info", "-plist", part)
    mountpoint = info.get("MountPoint")
    require(isinstance(mountpoint, str) and mountpoint.startswith("/"),
            "Installed EFI partition is not mounted")
    root = Path(mountpoint)
    require(root.is_dir(), "Installed EFI mount point is absent")
    print(command(sys.executable, "-I", str(HERE / "verify_exact_efi.py"),
                  "--expected", str(expected), "--actual", str(root / "EFI")).decode(),
          end="", flush=True)


def grown_container_bytes(device):
    apfs = diskutil("apfs", "list", "-plist")
    matches = [row for row in apfs.get("Containers", [])
               if any(store.get("DeviceIdentifier") == f"{device}s2"
                      for store in row.get("PhysicalStores", []))]
    require(len(matches) == 1, "Expected one ADATA APFS container after transfer")
    capacity = matches[0].get("CapacityCeiling")
    require(isinstance(capacity, int) and 200 * (1 << 30) < capacity <= TARGET_BYTES,
            "ADATA APFS container did not grow to the physical drive")
    return capacity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", required=True)
    parser.add_argument("--target-serial-sha256", required=True)
    parser.add_argument("--erase", choices=["ADATA-SU630"], required=True)
    args = parser.parse_args()
    raise SystemExit(
        "Historical final-3 write is disabled: this image lacks the Navi 21 "
        "userspace overlay and its original EFI lacked CryptexFixup. Follow "
        "ports/z790-navi21/BUILD-CORRECTION-20261218.md and build a new "
        "offline GPU image before writing a physical disk."
    )
    require(os.geteuid() == 0, "Use sudo only for this physical write")
    require(re.fullmatch(r"[0-9a-f]{64}", args.target_serial_sha256),
            "Expected the exact serial fingerprint printed by the read-only preflight")
    require(command("/usr/bin/sw_vers", "-buildVersion").decode().strip() == "25G429",
            "Expected dogansan's Tahoe 25G429 host")
    require(EVIDENCE.is_file() and CHECK["sha256"](EVIDENCE) == EVIDENCE_SHA256,
            "Final evidence differs from the checked report")
    evidence = json.loads(EVIDENCE.read_text())
    image = Path(evidence["image_path"]).resolve(strict=True)
    expected_efi = Path(evidence["efi_path"]).resolve(strict=True)
    require(image.is_file() and image.stat().st_size == IMAGE_BYTES
            and evidence.get("image_sha256") == IMAGE_SHA256
            and expected_efi == image.parent / "work/boot-efi/payload/EFI"
            and expected_efi.is_dir() and BACKUP.is_file(),
            "Final image, EFI or verified backup path changed")
    work = image.parent / "work"
    companion_files = {
        "kit_json_sha256": image.parent.parent / "kit-work/share/kit.json",
        "bootkc_sha256": work / "BootKernelExtensions.kc",
        "binder_record_sha256": work / "post/hao-opencore/kc-binder.json",
        "efi_manifest_sha256": work / "boot-efi/manifest.json",
        "efi_config_sha256": expected_efi / "OC/config.plist",
        "build_record_sha256": work / "build.json",
    }
    for field, path in companion_files.items():
        require(path.is_file() and CHECK["sha256"](path) == evidence.get(field),
                f"Final build companion differs before transfer: {field}")
    manifest = json.loads(companion_files["efi_manifest_sha256"].read_text())
    files = manifest.get("files")
    require(manifest.get("schema") == 1 and manifest.get("kind") == "hao-prepared-efi"
            and manifest.get("kernel_collection_sha256") == evidence["bootkc_sha256"]
            and isinstance(files, dict) and bool(files),
            "Final EFI manifest differs from the checked BootKC")
    efi_payload = expected_efi.parent
    for name, digest in files.items():
        path = efi_payload / name
        require(not Path(name).is_absolute() and ".." not in Path(name).parts
                and path.is_file() and not path.is_symlink() and CHECK["sha256"](path) == digest,
                f"Final EFI file differs from its manifest: {name}")
    require(not any(path.is_file() and path.relative_to(efi_payload).as_posix() not in files
                    for path in efi_payload.rglob("*")),
            "Final EFI has files absent from its manifest")
    device, info, _ = CHECK["target"]()
    tree = info.get("DeviceTreePath") or info.get("IORegistryEntryName")
    require(tree and CHECK["serial_fingerprint"]() == args.target_serial_sha256,
            "ADATA serial fingerprint differs from the read-only preflight")
    apfs = CHECK["plist"]("/usr/sbin/diskutil", "apfs", "list", "-plist")
    for path in (Path("/"), image, expected_efi, BACKUP, EVIDENCE):
        stores = CHECK["physical_stores"](path, apfs)
        require(stores and device not in stores,
                f"The source or running system is on the ADATA: {path}")
    print("Rechecking the exact backup and image before erasing the ADATA...", flush=True)
    require(CHECK["sha256"](BACKUP) == CHECK["EXPECTED_BACKUP_SHA256"],
            "ADATA backup archive differs from the verified copy")
    require(CHECK["sha256"](image) == IMAGE_SHA256,
            "Final image differs from the verified copy")
    old_last = IMAGE_BYTES // SECTOR - 1
    new_last = TARGET_BYTES // SECTOR - 1
    source_stat = image.stat()
    with image.open("rb") as source:
        table = read_gpt(source.fileno(), old_last)  # Reject unexpected image layout before touching the target.
        current_target(device, args.target_serial_sha256, tree)
        print(f"Erasing all six existing partitions on {info['MediaName']} ({device}, {TARGET_BYTES} bytes).",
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
            source_digest = stream_source(source.fileno(), disk)
            os.fsync(disk)
            require(source_digest == IMAGE_SHA256, "Written source image hash differs; do not boot")
            require(os.fstat(source.fileno()).st_mtime_ns == source_stat.st_mtime_ns
                    and image.stat().st_mtime_ns == source_stat.st_mtime_ns,
                    "Source image changed during transfer; do not boot")
            require(stream_readback(disk) == IMAGE_SHA256,
                    "Physical readback differs from final image; do not boot")
            current_target(device, args.target_serial_sha256, tree)
            relocate_gpt(disk, table, old_last, new_last)
        finally:
            os.close(disk)
    current_target(device, args.target_serial_sha256, tree)
    print(command("/usr/sbin/diskutil", "list", f"/dev/{device}").decode(),
          end="", flush=True)
    # Disk Arbitration can take a moment to publish the newly written slices.
    partitions_ready = False
    for _ in range(12):
        try:
            rows = [diskutil("info", "-plist", f"{device}s{n}") for n in (1, 2)]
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
    capacity = grown_container_bytes(device)
    installed_efi(device, expected_efi)
    current_target(device, args.target_serial_sha256, tree)
    print(json.dumps({"status": "ADATA_TRANSFER_COMPLETE; physical boot not tested",
                      "target_this_boot": device, "target_model": "ADATA SU630",
                      "target_serial_sha256": args.target_serial_sha256,
                      "image_sha256": IMAGE_SHA256, "image_bytes": IMAGE_BYTES,
                      "gpt_relocated_to_bytes": TARGET_BYTES,
                      "apfs_capacity_bytes": capacity,
                      "installed_efi": "byte-identical to final image EFI"}, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"ADATA TRANSFER STOPPED: {error}")
