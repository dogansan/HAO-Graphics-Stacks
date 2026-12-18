#!/usr/bin/env python3.14
"""Read-only preflight for the audited Navi 21 image and dedicated ADATA SSD.

No mount, unmount or disk-write command is issued here. The physical disk
number may change after every boot; identify the target again by hardware.
"""

import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE / "inspect_adata_write.py"))
EVIDENCE = Path("/Volumes/HAOIMG/z790-hao-final-26B131-navi21-2/final-evidence.json")
AUDIT = EVIDENCE.with_name("navi21-image-audit.json")
BACKUP = Path("/Volumes/HAOBUILD/adata-su630-backup/adata-su630-240gb.img.gz")
PUBLISHED_EVIDENCE = HERE / "final-evidence-reported-navi21-20261218.json"
PUBLISHED_AUDIT = HERE / "navi21-image-audit-reported-20261218.json"
IMAGE_SHA256 = "3824344b52dcfd872b1212c42a98e8106a79164aad6c866b6bddfb4c5a60f492"
BACKUP_SHA256 = "2b288463092997a7eca5d9dc86705705c10367b8d824b5bf03212b6ad24bf727"
SERIAL_SHA256 = "83b6fdfc25e5603db3543069177115ab752df29ec50156633335585446015c2c"
IMAGE_BYTES = 100 * (1 << 30)
TARGET_BYTES = 240057409536


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def output(*args):
    return subprocess.check_output([str(arg) for arg in args], stderr=subprocess.PIPE)


def plist(*args):
    return plistlib.loads(output(*args))


def target():
    listed = plist("/usr/sbin/diskutil", "list", "-plist")
    candidates = []
    for row in listed.get("AllDisksAndPartitions", []):
        device = row.get("DeviceIdentifier", "")
        if not re.fullmatch(r"disk\d+", device):
            continue
        info = OLD["disk_info"](device)
        # An APFS container can inherit the underlying SATA media name. Only
        # the physical device may be considered for a whole-disk write.
        if (info.get("MediaName") == "ADATA SU630"
                and info.get("VirtualOrPhysical") == "Physical"):
            candidates.append((device, info, row))
    require(len(candidates) == 1, "Expected exactly one physical ADATA SU630 disk")
    device, info, row = candidates[0]
    require(info.get("DeviceIdentifier") == device and info.get("WholeDisk") is True
            and info.get("Internal") is True and info.get("VirtualOrPhysical") == "Physical"
            and info.get("BusProtocol") == "SATA" and info.get("MediaName") == "ADATA SU630"
            and info.get("TotalSize") == TARGET_BYTES and info.get("DeviceBlockSize") == 512,
            "ADATA model, physical bus, capacity or sector size differs")
    parts = row.get("Partitions", [])
    require(len(parts) == 2 and
            [part.get("DeviceIdentifier") for part in parts] == [f"{device}s1", f"{device}s2"] and
            [part.get("Content") for part in parts] == ["EFI", "Apple_APFS"] and
            200_000_000 <= parts[0].get("Size", 0) <= 220_000_000 and
            200 * (1 << 30) < parts[1].get("Size", 0) <= TARGET_BYTES,
            "ADATA does not have the two-partition layout left by the earlier GG test")
    return device, info, parts


def inspect(*, allow_root=False):
    require(allow_root or os.geteuid() != 0, "Run the read-only preflight as the regular Tahoe user")
    require(output("/usr/bin/sw_vers", "-buildVersion").decode().strip() == "25G429",
            "Expected dogansan's Intel Tahoe 25G429 host")
    evidence_path = EVIDENCE.resolve(strict=True)
    audit_path = AUDIT.resolve(strict=True)
    backup = BACKUP.resolve(strict=True)
    evidence = json.loads(evidence_path.read_text())
    audit = json.loads(audit_path.read_text())
    require(evidence == json.loads(PUBLISHED_EVIDENCE.read_text()),
            "Final image evidence differs from dogansan's reported Navi 21 build")
    require(audit == json.loads(PUBLISHED_AUDIT.read_text()),
            "Installed Navi 21 image audit differs from the reported pass")
    stated_image = Path(evidence["image_path"])
    require(stated_image == EVIDENCE.parent / "assembly/target.img" and not stated_image.is_symlink(),
            "Final image path is not the named Z790 file image")
    image = stated_image.resolve(strict=True)
    require(image.is_file() and image.stat().st_size == IMAGE_BYTES
            and evidence["image_bytes"] == IMAGE_BYTES and
            evidence["image_sha256"] == audit["image_sha256"] == IMAGE_SHA256,
            "Final Navi 21 image path, size or recorded hash differs")
    build_root = image.parent
    work = build_root / "work"
    companion = {
        "kit_json_sha256": build_root.parent / "kit-work/share/kit.json",
        "bootkc_sha256": work / "BootKernelExtensions.kc",
        "binder_record_sha256": work / "post/hao-opencore/kc-binder.json",
        "efi_manifest_sha256": work / "boot-efi/manifest.json",
        "efi_config_sha256": work / "boot-efi/payload/EFI/OC/config.plist",
        "build_record_sha256": work / "build.json",
    }
    for field, path in companion.items():
        require(path.is_file() and sha(path) == evidence[field],
                f"Final build companion differs: {field}")
    efi_root = work / "boot-efi/payload"
    require(Path(evidence["efi_path"]).resolve(strict=True) == (efi_root / "EFI").resolve(strict=True),
            "Exported EFI path differs from the bound image record")
    manifest = json.loads(companion["efi_manifest_sha256"].read_text())
    files = manifest.get("files", {})
    require(manifest.get("schema") == 1 and manifest.get("kind") == "hao-prepared-efi"
            and manifest.get("os_build") == "26B131"
            and manifest.get("kernel_collection_sha256") == evidence["bootkc_sha256"]
            and manifest.get("kernel_repairs_applied") is True
            and isinstance(files, dict) and bool(files),
            "Exported EFI manifest differs from the bound BootKC")
    for name, digest in files.items():
        path = efi_root / name
        require(not Path(name).is_absolute() and ".." not in Path(name).parts
                and path.is_file() and not path.is_symlink() and sha(path) == digest,
                f"Exported EFI differs from its manifest: {name}")
    require(not any(path.is_file() and path.relative_to(efi_root).as_posix() not in files
                    for path in efi_root.rglob("*")),
            "Exported EFI has files absent from its manifest")
    gate = runpy.run_path(str(HERE / "check_cryptex_efi.py"))["check"]
    gate(efi_root)
    arguments = plistlib.loads(companion["efi_config_sha256"].read_bytes())["NVRAM"]["Add"][
        "7C436110-AB2A-4BBB-A880-FE41995C9F82"]["boot-args"].split()
    require("-radvesa" not in arguments, "Final Navi 21 EFI still disables AMD acceleration")
    device, info, parts = target()
    serial_hash = OLD["serial_fingerprint"]()
    require(serial_hash == SERIAL_SHA256, "ADATA serial fingerprint differs from its prior guarded transfer")
    apfs = plist("/usr/sbin/diskutil", "apfs", "list", "-plist")
    containers = [row for row in apfs.get("Containers", [])
                  if any(store.get("DeviceIdentifier") == f"{device}s2"
                         for store in row.get("PhysicalStores", []))]
    require(len(containers) == 1 and containers[0].get("CapacityCeiling", 0) > 200 * (1 << 30),
            "ADATA APFS container no longer matches the prior expanded GG target")
    sources = {"running_system": Path("/"), "image": image, "final_efi": efi_root,
               "evidence": evidence_path, "audit": audit_path, "backup": backup}
    stores = {name: sorted(OLD["physical_stores"](path, apfs)) for name, path in sources.items()}
    require(all(stores.values()) and all(device not in names for names in stores.values()),
            "A source, backup or running system is on the ADATA")
    require(sha(image) == IMAGE_SHA256, "Actual 100 GiB image differs from the audited build")
    require(sha(backup) == BACKUP_SHA256, "ADATA backup archive differs from its verified copy")
    current = OLD["disk_info"](device)
    identity_path = info.get("DeviceTreePath") or info.get("IORegistryEntryName")
    require(identity_path and current.get("MediaName") == info.get("MediaName")
            and current.get("TotalSize") == info.get("TotalSize")
            and (current.get("DeviceTreePath") or current.get("IORegistryEntryName")) == identity_path,
            "ADATA identity changed during the read-only inspection")
    return {
        "status": "NAVI21_ADATA_PREFLIGHT_PASSED; NO DISK WRITTEN",
        "target_this_boot": device,
        "target_model": "ADATA SU630",
        "target_bytes": TARGET_BYTES,
        "target_serial_sha256": serial_hash,
        "prior_partition_count": len(parts),
        "source_physical_disks": stores,
        "image_bytes": IMAGE_BYTES,
        "image_sha256": IMAGE_SHA256,
        "bootkc_sha256": evidence["bootkc_sha256"],
        "efi_config_sha256": evidence["efi_config_sha256"],
        "overlay_manifest_sha256": audit["overlay_manifest_sha256"],
        "backup_sha256": BACKUP_SHA256,
        "backup_integrity": "hash matches the previously gzip-tested archive",
    }


def main():
    print(json.dumps(inspect(), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"NAVI21 ADATA PREFLIGHT STOPPED: {error}")
