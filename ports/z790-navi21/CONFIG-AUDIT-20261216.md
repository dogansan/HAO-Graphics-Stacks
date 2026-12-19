# Z790 OpenCore audit: inherited Tahoe reference

**Current candidate:** The [December 16 first-boot source](firstboot/README.md)
prunes the inherited Tahoe EFI to six enabled kexts and publishes 32
provisional board reasons plus exact kext-file inventories. Its static
`config_reasons.py check` passes with zero untraced elements. The 67/17
findings below describe the **earlier Tahoe reference**, not that candidate.
No complete Z790 image or physical Golden Gate boot has been verified.

This is the decision record for dogansan's **sanitized Tahoe reference**, not
a boot-qualified Golden Gate EFI. The reference and the locally generated
base EFI pass OpenCore 1.0.5 `ocvalidate`; HAO's stricter
`config_reasons.py check` reports **67 elements without Z790 reasons** on
the updated public reference. The previously generated private base EFI
reported 66 with the earlier reference, including one supplied Bluetooth
controller-information entry that the public reference omits. A fresh base
EFI and its audit are still needed. The first audit failure masks a second
check: among the enabled kext bundles, 13 have
no HAO provenance record and four differ from the HAO-pinned bytes. Do not
add generic or `UNTRACED` reasons merely to make the check pass.

The current audit was run against the updated public
[`reference/EFI/OC/config.plist`](reference/EFI/OC/config.plist); the earlier
private base EFI was audited before the ASPM update. The public config has dummy identity
values. No private serial, MLB, ROM, UUID or third-party binary belongs in
this repository. `hao-opencore` changes the EFI again after the base step;
its final exported EFI needs a **second** audit against the exact built
BootKC. No HAO Z790 image has been built or booted.

## December 16 Tahoe evidence update

Dogansan supplied a second sanitized Tahoe `25G429` config. We downloaded
the 50,129-byte file from his transfer, verified SHA-256
`4785c40f632ae4764f0254eb0fa93bc41ce11fd14d9f20e1991b1742a964e3e6`,
confirmed that its identity placeholders match the existing public reference,
and ran the pinned OpenCore 1.0.5 `ocvalidate` with **no issues found**. A
recursive comparison with the earlier reference finds only four additions:
`pci-aspm-default=<00000000>` on the root port and endpoint of each reported
Gen5 NVMe. The new config is now the public
[`reference/EFI/OC/config.plist`](reference/EFI/OC/config.plist). It remains a
Tahoe reference with 21 enabled kext entries, mixed PlatformInfo models,
the old CPU display override and the old Wi-Fi spoof. Dogansan's proposed
minimal `MacPro7,1` Golden Gate configuration is **not** contained in it.

His read-only Tahoe IORegistry report identifies an Intel BE200 (`8086:272b`)
at the ARPT path, the Crucial T700 (`c0a9:5419`) and TeamGroup Z540
(`1987:5026`) on the two Gen5 paths, Intel I226-V (`8086:125c`) at the
Ethernet path, Intel VMD (`8086:a77f`) at `Pci(0xE,0x0)`, and Intel Z790 SATA
AHCI (`8086:7a62`) at `Pci(0x17,0x0)`. He reports that `AppleIGC` 1.8d1 binds
the I226-V as `en0` on **Tahoe**; this is not yet a Golden Gate result. He
reports no active Tahoe Wi-Fi kext or Wi-Fi interface and confirms that the
Broadcom-looking BE200 properties were left over from an older card. These
hardware and binding observations are tester reports; we have not reproduced
them on the physical Z790.

## Decisions before producing an image

| Inherited item | Decision and evidence still needed |
| --- | --- |
| `PlatformInfo`: `MacPro7,1` Generic but `Mac15,14` DataHub/SMBIOS | Dogansan proposes consistent `MacPro7,1` with `Automatic=true`, board ID `Mac-27AD2F918AE68F61`, BoardType 11 and ChassisType 7. Implement and validate that proposal in a **new** Golden Gate candidate; it is not in the supplied updated Tahoe config. Preserve real identity values **only** in his private EFI. |
| `revcpu=1`, `revcpuname=Intel Core i9-14900K`, duplicate `revpatch` values | Remove the stale 14900K display override; the tester confirmed an i5-14600K. Select one RestrictEvents namespace/value only after checking whether that kext is enabled for Darwin 27. |
| `csr-active-config=ff0f0000` | Do not carry this broad Tahoe value into the HAO image. Compare the final HAO security policy and record the precise value in the final EFI audit. |
| `PciRoot(0x0)/Pci(0x1C,0x0)/Pci(0x0,0x0)` | Dogansan now identifies the physical card as Intel BE200 (`8086:272b`) and the `IOName=pci14e4,43a0` plus text `device-id` as an unused Broadcom spoof left from a prior card. Omit those properties and all BE200 Wi-Fi entries from the first Golden Gate candidate; leave his working Tahoe EFI untouched. |
| `PciRoot(0x0)/Pci(0x6,0x0)` and `PciRoot(0x0)/Pci(0x1A,0x0)` | The updated sanitized reference contains `pci-aspm-default=<00000000>` as Data on both root ports and endpoints. Dogansan reports that this, with NVMeFix 1.1.4 and no NVMeBlocker, stopped his Tahoe IONVMeFamily panic. Carry the four-path layout into the offline candidate and verify both devices and panic behavior on Golden Gate. |
| Five inherited Kernel/Patch entries | Three are old Hyper-Threading edits and two stub RTC/ACPI functions. None has a recorded 26B131 BootKC match. Disable or remove them from the first candidate unless a specific required function is independently rebound and verified against that exact BootKC. HAO's own BootKC-bound repairs are separate. |
| Darwin-26-limited kext entries | `AppleALC`, `RestrictEvents`, `SMCSuperIO`, `CPUFriend`, `CPUFriendDataProvider`, `IOSkywalkFamily`, `IO80211FamilyLegacy` and its AirPort plug-in, `BlueToolFixup`, `IntelBluetoothFirmware`, and `IntelBTPatcher` cannot load on Darwin 27 under the reference's `MaxKernel`. Do not describe the corresponding features as supplied by this EFI. A later Golden Gate-specific path needs its own source, range, dependency and physical test. `AMFIPass` is limited to Darwin 25. |
| `XhciPortLimit`, `ReleaseUsbOwnership`, board `USBMap.kext` | Keep only the settings justified by this board's mapped controller and physical USB test. The actual USB map and firmware handoff must be reviewed together. |
| EFI kext provenance | Pin exact upstream release/source and SHA-256 for every kext retained for the Golden Gate candidate. A matching version string is insufficient; the HAO audit compares every file. See the table below. |

## BE200 Wi-Fi is a separate Golden Gate port

KGP's [AirportItlwm-Tahoe](https://github.com/kgp-macPro/AirportItlwm-Tahoe)
includes BE200 support for **Tahoe** and requires OCLP-CustoMac's matching
Ventura Legacy wireless root patches. The driver alone does not supply that
environment. Neither this BE200 driver path nor its OCLP dependency has been
ported and physically qualified on Golden Gate. The X299 SimpleBCM result
concerns a Broadcom card and does not establish Z790 BE200 support.

The supplied Z790 Tahoe EFI contains `AirportItlwm.kext`, but its OpenCore
entry is **disabled** and limited to Darwin 26 (`MaxKernel=26.99.99`). It also
has enabled `IOSkywalkFamily.kext`, `IO80211FamilyLegacy.kext`, and
`AirPortBrcmNIC.kext` entries limited to Darwin 26; the
`IOSkywalkFamily` block labelled for the OCLP Wi-Fi fix ends at Darwin 25.
Dogansan now reports that no Wi-Fi kext was loaded on that Tahoe boot;
I226-V Ethernet was his active `en0`. He identifies the
Broadcom-looking PCI properties as an obsolete spoof. Keep the original Tahoe
EFI as his working reference. For the first HAO Golden Gate candidate, do not claim or
depend on BE200 Wi-Fi. Assess it separately using the now identified PCI
binding, the exact Tahoe driver build and the OCLP root-patch inputs, then
port and validate both dependencies on a recoverable Golden Gate test system.

## Element-by-element disposition for the 67 public-reference entries

`Review` means a **blocking decision**, not approval. `Candidate` means the
Tahoe value can be carried into an offline candidate with a Z790-specific
reason and source evidence; physical Golden Gate behavior remains untested.

### ACPI (2)

| Element | Disposition |
| --- | --- |
| `acpi:SSDT-PC00-RP01-ARPT.aml` | Review the ARPT bridge against this BIOS 2301 ACPI namespace and actual wireless PCI path. |
| `acpi:dogansan.aml` | Review its CPU/GPU bridge objects against a fresh Z790 IORegistry/DSDT dump. Keep the original AML hash and disassembly paired. |

### Booter quirks (10)

These are inherited from a working Tahoe firmware configuration, not from
the generic QEMU EFI. Record the indicated firmware reason for each retained
setting in target `platform_data`; validate the complete combination on the
real Z790 before declaring it qualified.

| Element | Disposition |
| --- | --- |
| `booter-quirk:AllowRelocationBlock` | Review memory-map requirement on BIOS 2301. |
| `booter-quirk:AvoidRuntimeDefrag` | Candidate for PC UEFI runtime services; check with this firmware. |
| `booter-quirk:DevirtualiseMmio` | Review MMIO map and any board-specific whitelist. |
| `booter-quirk:EnableSafeModeSlide` | Candidate; verify safe-mode slide if needed. |
| `booter-quirk:FixupAppleEfiImages` | Candidate; verify Apple EFI loader compatibility. |
| `booter-quirk:ProtectUefiServices` | Review UEFI runtime-service mapping. |
| `booter-quirk:ProvideCustomSlide` | Candidate; verify boot slide with this firmware. |
| `booter-quirk:RebuildAppleMemoryMap` | Review the board's actual UEFI memory map. |
| `booter-quirk:SetupVirtualMap` | Candidate; verify runtime-service virtual map. |
| `booter-quirk:SyncRuntimePermissions` | Review firmware memory-attribute requirements. |

### Device properties (9)

| Element | Disposition |
| --- | --- |
| `device:PciRoot(0x0)/Pci(0x1,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)` | Candidate RX 6800 XT path and `1002:73bf`; confirm path, revision and every injected property on HAO. The inherited `ATY,BelknapParent` value is not proof of framebuffer attachment. |
| `device:PciRoot(0x0)/Pci(0x17,0x0)` | Identified as Intel Z790 PCH SATA AHCI `8086:7a62`, using AppleAHCI on Tahoe. Decide whether its `built-in` injection is needed in the candidate. |
| `device:PciRoot(0x0)/Pci(0x1A,0x0)` | Root port for the reported TeamGroup Z540; the updated reference adds ASPM-off Data here. Retest on Golden Gate. |
| `device:PciRoot(0x0)/Pci(0x1A,0x0)/Pci(0x0,0x0)` | Reported TeamGroup T-FORCE Z540 `1987:5026`; four-path ASPM-off data is now in the reference. Retest on Golden Gate. |
| `device:PciRoot(0x0)/Pci(0x1C,0x0)/Pci(0x0,0x0)` | Physical Intel BE200 `8086:272b`; tester confirms inherited Broadcom spoof is stale. Omit Wi-Fi properties from the initial candidate. Do not edit the working Tahoe EFI. |
| `device:PciRoot(0x0)/Pci(0x1C,0x3)/Pci(0x0,0x0)` | Intel I226-V `8086:125c` bound to AppleIGC 1.8d1 as `en0` on Tahoe. Retest binding and link on Golden Gate. |
| `device:PciRoot(0x0)/Pci(0x6,0x0)` | Root port for the reported Crucial T700; the updated reference adds ASPM-off Data here. Retest on Golden Gate. |
| `device:PciRoot(0x0)/Pci(0x6,0x0)/Pci(0x0,0x0)` | Reported Crucial T700 `c0a9:5419`; four-path ASPM-off data is now in the reference. Retest on Golden Gate. |
| `device:PciRoot(0x0)/Pci(0xE,0x0)` | Identified as Intel Raptor Lake VMD `8086:a77f`; review whether `built-in` is needed. |

### Kernel patches (5)

| Element | Disposition |
| --- | --- |
| `kernel-patch:Disable ACPI logging` | Remove from initial 26B131 candidate; no target-byte proof. |
| `kernel-patch:Disable RTC wake scheduling` | Remove from initial 26B131 candidate; no target-byte proof. |
| `kernel-patch:force HT enabled for High Sierra or earlier (untested)` | Remove from Golden Gate-only candidate; version range excludes Darwin 27. |
| `kernel-patch:force HT enabled for Mojave to Sonoma` | Remove from Golden Gate-only candidate; version range excludes Darwin 27. |
| `kernel-patch:force HT enabled for Sequoia or later` | Remove pending 26B131 BootKC byte verification and a CPU-specific reason. |

### Kernel and UEFI quirks (8)

| Element | Disposition |
| --- | --- |
| `kernel-quirk:AppleXcpmCfgLock` | Review BIOS CFG Lock state; candidate only if the lock is present. |
| `kernel-quirk:CustomSMBIOSGuid` | Review with the selected `MacPro7,1` spoof mode. |
| `kernel-quirk:DisableIoMapper` | Review actual VT-d/DMAR firmware state. |
| `kernel-quirk:DisableRtcChecksum` | Review RTC/CMOS behavior on BIOS 2301. |
| `kernel-quirk:PowerTimeoutKernelPanic` | Review any measured device power timeout and desired panic policy. |
| `kernel-quirk:ProvideCurrentCpuInfo` | Candidate for the 14th-gen CPU; verify CPU identity and topology after boot. |
| `kernel-quirk:XhciPortLimit` | Review against board USB map; do not carry merely because Tahoe did. |
| `uefi-quirk:ReleaseUsbOwnership` | Review BIOS USB handoff and USBMap together. |

### Kext reasons (14)

Every **retained** entry also requires byte-level provenance; an entry
disabled for Darwin 27 should be removed from a Golden Gate-only EFI rather
than counted as working hardware.

| Element | Disposition |
| --- | --- |
| `kext:ASMedia.kext` | Identify the actual ASMedia controller and pin the injector source before retaining. |
| `kext:AppleALC.kext` | Remove from first candidate: reference `MaxKernel=26.99.99`; qualify audio separately. |
| `kext:AppleIGC.kext` | Candidate for reported I226-V; pin 1.8d1 source/bytes and test link on HAO. |
| `kext:CPUFriend.kext` | Remove from first candidate: `MaxKernel=26.99.99`; its data provider also needs a CPU-specific source. |
| `kext:CPUFriendDataProvider.kext` | Remove with CPUFriend until a Darwin-27 CPU power profile is justified. |
| `kext:IntelBTPatcher.kext` | Remove from first candidate: `MaxKernel=26.99.99`; test Bluetooth separately. |
| `kext:IntelBluetoothFirmware.kext` | Remove from first candidate: `MaxKernel=26.99.99`; test Bluetooth separately. |
| `kext:IntelMausiEthernet.kext` | Identify a second supported Ethernet controller or remove; I226-V is reported on AppleIGC. |
| `kext:NVMeFix.kext` | Candidate for Gen5 NVMe/ASPM path; pin 1.1.4 source/bytes and retest on HAO. |
| `kext:SMCProcessor.kext` | Optional VirtualSMC sensor plug-in; pin source or omit for first boot. |
| `kext:SMCSuperIO.kext` | Remove from first candidate: `MaxKernel=26.99.99`. |
| `kext:USBMap.kext` | Candidate board USB map; confirm ports/controllers, retain source and exact hash. |
| `kext:VirtualSMC.kext` | Required PC SMC emulation candidate; pin the actual 1.3.9 release bytes. |
| `kext:WhateverGreen.kext` | Candidate Navi 21/Lilu companion; pin actual 1.7.2 bytes and test the exact boot args on 26B131. |

### NVRAM Add and Delete (19)

The GUID prefix below is part of the full audit element. `4D1...` is
`4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102`; `7C4...` is
`7C436110-AB2A-4BBB-A880-FE41995C9F82`.

| Element | Disposition |
| --- | --- |
| `nvram-add:4D1...:revcpu` | Remove stale CPU override. |
| `nvram-add:4D1...:revcpuname` | Remove stale 14900K name. |
| `nvram-add:4D1...:revpatch=sbvmm,cpuname` | Remove `cpuname`; record any remaining `sbvmm` purpose. |
| `nvram-add:4D1...:rtc-blacklist` | Empty data in reference; remove unless board RTC evidence requires it. |
| `nvram-add:7C4...:ForceDisplayRotationInEFI` | Zero value; remove unless a tested display reason exists. |
| `nvram-add:7C4...:SystemAudioVolume` | Review user preference; not a graphics/boot requirement. |
| `nvram-add:7C4...:bluetoothExternalDongleFailed` | Remove stale Bluetooth state from candidate. |
| `nvram-add:7C4...:bluetoothInternalControllerInfo` | Remove supplied controller cache; generator already removes its data. |
| `nvram-add:7C4...:csr-active-config=ff0f0000` | Replace with explicitly reviewed HAO value before image assembly. |
| `nvram-add:7C4...:prev-lang:kbd` | Remove. A retained firmware value prevented the X299 Language Chooser. |
| `nvram-add:7C4...:revpatch=cpuname,sbvmm` | Remove duplicate/stale namespace and `cpuname`. |
| `nvram-add:7C4...:run-efi-updater` | Candidate `No` for non-Apple firmware; keep matching Delete entry if retained. |
| `nvram-delete:4D1...:rtc-blacklist` | Remove with its empty Add value unless RTC evidence exists. |
| `nvram-delete:7C4...:ForceDisplayRotationInEFI` | Remove with the corresponding Add value. |
| `nvram-delete:7C4...:SystemAudioVolume` | Remove or retain only with reviewed Add policy. |
| `nvram-delete:7C4...:bluetoothExternalDongleFailed` | Remove with stale Bluetooth Add value. |
| `nvram-delete:7C4...:bluetoothInternalControllerInfo` | Review whether clearing old controller state is required on a first Golden Gate boot. |
| `nvram-delete:7C4...:prev-lang:kbd` | Keep for the first 26B131 setup: clear the firmware value so HAO enters Language Chooser. |
| `nvram-delete:7C4...:run-efi-updater` | Candidate: enforce the `No` value above at boot. |

### Misc security (1)

| Element | Disposition |
| --- | --- |
| `security:ExposeSensitiveData=7` | Review exactly which OpenCore data HAO tooling needs; the generic reference records 15, but copying its value without a Z790 reason is not an audit. |

## Kext provenance gate

The private generated base EFI currently has **13 enabled top-level bundles
without an HAO provenance record**: `AppleALC`, `WhateverGreen`,
`SMCProcessor`, `SMCSuperIO`, `IntelMausiEthernet`, `CPUFriend`,
`CPUFriendDataProvider`, `NVMeFix`, `ASMedia`, `AppleIGC`, `USBMap`,
`IntelBluetoothFirmware`, and `IntelBTPatcher`. Four more have a HAO entry
but different files: `Lilu`, `VirtualSMC`, `RestrictEvents`, and
`BlueToolFixup`. The latter two are already limited below Darwin 27 in the
reference. An upstream release URL, exact version, bundle-file hashes and
licence are required for each retained third-party bundle. A local handoff
hash alone records what was received; it does not establish upstream origin.

## Remaining integration actions

Dogansan proposes a first-boot kext set limited to `Lilu`, `VirtualSMC`,
`WhateverGreen`, `NVMeFix`, `AppleIGC`, and his board `USBMap`, with
`SMCProcessor` optional. He proposes removing `IntelMausiEthernet`,
`ASMedia`, `AppleALC`, `CPUFriend*`, `SMCSuperIO`, `RestrictEvents` and all
Wi-Fi/Bluetooth entries from that first candidate. The supplied config has
**not** made those changes. The single SHA-256 value he provided for each
bundle has not yet been matched to a defined packaging or tree-hash method
and exact upstream release/tag; no byte-level provenance gate has passed.

1. Build a **new**, private Golden Gate candidate from the updated Tahoe
   reference. Apply the agreed minimal kext selection, remove the stale
   BE200/Broadcom spoof, old CPU display override and unbound Tahoe kernel
   patches, and make all PlatformInfo model fields consistent. Preserve the
   physical Tahoe EFI and private SMBIOS values as the rollback baseline.
2. Resolve and record exact upstream release identities and full-file hashes
   for each retained third-party kext, plus the local USBMap source and port
   layout. Test `WhateverGreen`, `NVMeFix` and `AppleIGC` on the exact Golden
   Gate target; their Tahoe binding is not a Darwin-27 result.
3. Check CPU topology before claiming it in the target: [Intel specifies](https://www.intel.com/content/www/us/en/products/sku/236799/intel-core-i5-processor-14600k-24m-cache-up-to-5-30-ghz/specifications.html)
   the i5-14600K as **14 physical cores, 20 threads** (6 P + 8 E), while the
   tester's reported `machdep.cpu.core_count=20` may describe macOS's exposed
   topology rather than physical cores. Record the raw CPU report and its
   source. Review CFG Lock, VT-d/`DisableIoMapper`, USB handoff and VMD
   settings against the final candidate rather than copying the Tahoe quirks.
4. Ask whether a compatible Broadcom card is available for a later SimpleBCM
   test and whether the BE200 can be disabled in BIOS for the first HAO boot.
   Neither is required to complete the offline build; the first boot must not
   depend on Wi-Fi.

Lock the new candidate hash, rerun `build-efi.py`, `ocvalidate` and the HAO
audit, and only then prepare the full HAO input store. The three Apple
archives are necessary but do not by themselves create the native,
extension, boot, DriverKit, Recovery, runtime or prelinked-kernel artifacts
required by `golden-run`.
