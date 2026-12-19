#!/usr/bin/env python3
"""Record the provisional, source-specific Z790 EFI reasons and file hashes.

This never claims a Golden Gate boot. The contributor's Tahoe EFI is the
source of the retained board configuration and kexts; independent upstream
kext identity and physical 26B131 behavior remain separate test gates.
"""

import hashlib
import argparse
import json
from pathlib import Path
import plistlib
import runpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--hao", type=Path, required=True)
parser.add_argument("--efi", type=Path, required=True)
parser.add_argument("--target", type=Path)
parser.add_argument("--audit-output", type=Path, required=True)
args = parser.parse_args()
HAO = args.hao.resolve(strict=True)
EFI = args.efi.resolve(strict=True)
TARGET = (args.target or HAO / "pipeline/targets/z790_navi21.json").resolve(strict=True)
CR = runpy.run_path(str(HAO / "patches/hao-opencore/src/config_reasons.py"))

reason = {}
reason["acpi:dogansan.aml"] = (
    "Contributor's Z790 Dark Hero SSDT from the booting Tahoe EFI: defines Darwin EC/USBX and CPU/GPU bridge "
    "objects. Its matching disassembly is in the Z790 reference. BIOS 2301 namespace and 26B131 behavior "
    "still require physical verification."
)

booter = {
    "AllowRelocationBlock": "retain the Tahoe-tested BIOS 2301 boot-memory relocation setting; verify it is needed on 26B131",
    "AvoidRuntimeDefrag": "preserve the Z790 UEFI runtime map while boot.efi lays out memory, as in the booting Tahoe EFI",
    "DevirtualiseMmio": "carry the Tahoe-tested Z790 MMIO mapping policy; confirm BIOS 2301 MMIO regions at first HAO boot",
    "EnableSafeModeSlide": "carry the Tahoe safe-mode KASLR slide behavior for this PC firmware",
    "FixupAppleEfiImages": "allow Apple EFI images on the Z790 PC firmware, as in the booting Tahoe EFI",
    "ProtectUefiServices": "retain the Tahoe runtime-service protection for BIOS 2301 pending a 26B131 boot",
    "ProvideCustomSlide": "pick a non-conflicting KASLR slide on the reported Z790 firmware memory map",
    "RebuildAppleMemoryMap": "retain the board's Tahoe memory-map reconstruction pending 26B131 inspection",
    "SetupVirtualMap": "supply the Z790 firmware runtime virtual map expected by boot.efi",
    "SyncRuntimePermissions": "retain BIOS 2301 runtime-memory attributes as in the working Tahoe EFI",
}
for name, text in booter.items():
    reason[f"booter-quirk:{name}"] = "Z790 provisional: " + text + "; Golden Gate not yet tested."

dev = {
    "PciRoot(0x0)/Pci(0x17,0x0)": "Intel Z790 PCH SATA AHCI 8086:7a62; built-in property inherited from contributor's booting Tahoe EFI; AppleAHCI attachment must be retested",
    "PciRoot(0x0)/Pci(0x1A,0x0)": "TeamGroup Z540 root port; pci-aspm-default=0 from contributor's Tahoe IONVMeFamily panic fix",
    "PciRoot(0x0)/Pci(0x1A,0x0)/Pci(0x0,0x0)": "TeamGroup Z540 1987:5026 endpoint; pci-aspm-default=0 from contributor's Tahoe IONVMeFamily panic fix",
    "PciRoot(0x0)/Pci(0x1C,0x3)/Pci(0x0,0x0)": "Intel I226-V 8086:125c, reported AppleIGC en0 on Tahoe; built-in property retained for the first wired 26B131 test",
    "PciRoot(0x0)/Pci(0x6,0x0)": "Crucial T700 root port; pci-aspm-default=0 from contributor's Tahoe IONVMeFamily panic fix",
    "PciRoot(0x0)/Pci(0x6,0x0)/Pci(0x0,0x0)": "Crucial T700 c0a9:5419 endpoint; pci-aspm-default=0 from contributor's Tahoe IONVMeFamily panic fix",
    "PciRoot(0x0)/Pci(0xE,0x0)": "Intel Raptor Lake VMD 8086:a77f; built-in property inherited from the working Tahoe EFI; necessity on Golden Gate untested",
}
for path, text in dev.items():
    reason[f"device:{path}"] = "Z790 provisional: " + text + "; retest on 26B131."

kernel = {
    "CustomSMBIOSGuid": "retain the contributor's MacPro7,1 firmware identity mode while OpenCore injects the locally held private SMBIOS; only a sanitized template is shared",
    "DisableIoMapper": "VT-d is enabled in the reported BIOS; carry Tahoe's DMAR bypass for the first Z790 HAO boot",
    "DisableRtcChecksum": "retain the contributor's Tahoe RTC/CMOS checksum policy until BIOS 2301 cold boots are checked",
    "PowerTimeoutKernelPanic": "retain Tahoe's power-state timeout panic policy for initial diagnosis; reassess after first boot",
    "ProvideCurrentCpuInfo": "OpenCore reports the i5-14600K hybrid topology to XNU; contributor measured 20 logical threads on Tahoe",
}
for name, text in kernel.items():
    reason[f"kernel-quirk:{name}"] = "Z790 provisional: " + text + "; 26B131 physical test pending."

kext_reason = {
    "AppleIGC.kext": "Contributor's AppleIGC 1.8d1 bound the Intel I226-V as en0 on Tahoe; first 26B131 wired-network candidate",
    "NVMeFix.kext": "Contributor's NVMeFix 1.1.4 with four PCI ASPM-off properties stopped the two reported Gen5 NVMe panics on Tahoe",
    "USBMap.kext": "Contributor's codeless Z790 USB map, with model changed to MacPro7,1; seven enabled ports require keyboard-port confirmation",
    "VirtualSMC.kext": "The ASUS PC has no Apple SMC; contributor's VirtualSMC 1.3.9 emulates the SMC for macOS boot",
    "WhateverGreen.kext": "Contributor's WhateverGreen 1.7.2 loads with Lilu; -radvesa disables Navi 21 acceleration for the first visible desktop test",
}
for name, text in kext_reason.items():
    reason[f"kext:{name}"] = "Z790 provisional: " + text + "; physical Golden Gate behavior not yet verified."

apple = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
reason[f"nvram-add:{apple}:run-efi-updater"] = (
    "run-efi-updater=No: a Mac firmware updater must not run against ASUS BIOS 2301."
)
reason[f"nvram-delete:{apple}:run-efi-updater"] = (
    "Delete any stored value before OpenCore writes run-efi-updater=No on this non-Apple firmware."
)
reason[f"nvram-delete:{apple}:prev-lang:kbd"] = (
    "Clear any retained firmware language value so HAO 26B131 enters the Language Chooser; "
    "the X299 first hardware setup required this before the setup interface appeared."
)
reason["security:ExposeSensitiveData=7"] = (
    "Carry the contributor's Tahoe OpenCore diagnostic exposure value 7 for initial Z790 boot evidence; "
    "review after first physical 26B131 boot."
)
reason["uefi-quirk:ReleaseUsbOwnership"] = (
    "Contributor reports BIOS XHCI hand-off enabled; carry Tahoe's OpenCore USB ownership handoff "
    "until the Z790 USBMap and keyboard port are checked on 26B131."
)

config = plistlib.loads((EFI / "config.plist").read_bytes())
dummy = {
    "SystemSerialNumber": "SERIAL000000",
    "BoardSerialNumber": "SERIAL000000",
    "MLB": "00000000000000000",
    "SystemUUID": "00000000-0000-0000-0000-000000000000",
    "ROM": b"\x00" * 6,
}
for section, values in config["PlatformInfo"].items():
    if isinstance(values, dict):
        for key, expected in dummy.items():
            if key in values and values[key] != expected:
                raise SystemExit(f"Non-placeholder PlatformInfo value: {section}/{key}")
missing = set(CR["missing"](config, CR["load_reasons"](), {}))
if set(reason) != missing:
    raise SystemExit(f"reason drift: missing={sorted(missing - set(reason))}; extra={sorted(set(reason) - missing)}")

bundles = sorted({item["BundlePath"].split("/Contents/")[0]
                  for item in config["Kernel"]["Add"] if item.get("Enabled")})
provenance = {}
for name in bundles:
    folder = EFI / "Kexts" / name
    files = {str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
             for path in sorted(folder.rglob("*")) if path.is_file()}
    if not files:
        raise SystemExit(f"enabled bundle has no files: {name}")
    provenance[name] = {
        "kind": "pinned-upstream-release" if name == "CryptexFixup.kext" else "contributor-supplied",
        "source": ("Acidanthera CryptexFixup 1.0.5 RELEASE; exact two files verified before EFI creation"
                   if name == "CryptexFixup.kext" else
                   "dogansan sanitized Tahoe Z790 EFI, locally locked bytes; upstream release identity pending"),
        "files": files,
    }

data = {
    "opencore_reasons": reason,
    "kext_provenance": provenance,
    "qualification": "Experimental Z790 26B131 first boot; Tahoe hardware evidence only; no Golden Gate physical boot yet",
}
target = json.loads(TARGET.read_text())
target["platform_data"] = data
TARGET.write_text(json.dumps(target, indent=2) + "\n")
args.audit_output.write_text(json.dumps(data, indent=2) + "\n")
print(f"Recorded {len(reason)} Z790 reasons and {len(provenance)} exact kext bundle file inventories")
