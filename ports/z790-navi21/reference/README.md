# Dogansan Z790 Tahoe EFI reference

This is the **derived, sanitized hardware reference** from the EFI and ACPI
handoff originally supplied by dogansan, published with his consent. It is
not his original archive and is not a complete or boot-tested HAO Golden Gate
EFI. The original archive had additional experimental A2X/NullMoth entries;
those are excluded from this reference.

- `EFI/OC/config.plist`: updated from his second, separately supplied clean
  Tahoe config on December 16. It adds `pci-aspm-default=<00000000>` as Data
  on the root port and endpoint of each reported Gen5 NVMe. The second
  handoff had SHA-256
  `4785c40f632ae4764f0254eb0fa93bc41ce11fd14d9f20e1991b1742a964e3e6`
  and differed from the earlier public config only by those four properties.
  Known OpenCore MOD-only false-valued keys were removed for the pinned
  official OpenCore 1.0.5 schema. Every serial, MLB, ROM and UUID value in
  `PlatformInfo` was replaced with a fixed placeholder, and the Bluetooth
  controller information was removed. OpenCore 1.0.5 `ocvalidate` passes.
- `EFI/OC/ACPI/*.aml`: his two enabled ACPI tables, checked for ACPI length
  and checksum. The accompanying `acpi-source/*.dsl` files are his supplied
  iasl disassemblies for inspection; they are not claimed to be the original
  authored source or a byte-identical rebuild recipe.
- `evidence/navi21-kdk-report-25G429.json`: his read-only report for a
  different Tahoe KDK build. We have not reproduced its executable hashes
  from that KDK on our host.
- `manifest.json`: SHA-256 of every published reference file.

The EFI tree intentionally lacks OpenCore, third-party kext and driver
binaries, resources and the Apple APFS driver. To create a local full hardware
reference, run [`../make_reference.py`](../make_reference.py) with your own
working EFI, the clean config, the pinned OpenCore release and the inspected
Apple driver. Follow the [step-by-step guide](../STEP-BY-STEP.md) for the HAO
build gates.

The inherited config still contains conflicting `MacPro7,1`/`Mac15,14`
PlatformInfo values, a stale CPU display override, a stale Broadcom spoof on
the physical Intel BE200 path, and the original Tahoe kext selection. It
must be revised for a Golden Gate candidate. No Darwin-27 boot or RX 6800 XT acceleration
is asserted by these files.
