# RX 6800 XT / Z790: HAO 26B131 test handoff

**Preparation only. No Z790 HAO image, EFI or accelerated RX 6800 XT result
is published here.** This plan is for a separate, recoverable HAO test
installation. The existing Tahoe and other Golden Gate installations remain
untouched.

## Tester-reported hardware

- Gigabyte RX 6800 XT, PCI `1002:73bf`, revision `0xc1`, subsystem `0x2328`.
- Reported PCI path: `PciRoot(0x0)/Pci(0x1,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)`.
- Samsung 3440 x 1440 display on DisplayPort; HDMI is available for a
  separate connector test.
- Reported ASUS ROG Maximus Z790 Dark Hero and Core i9-14900K. The tester's
  text says to adjust the CPU model if needed; confirm the exact board and
  CPU from the working Tahoe system before creating a target.
- Working Tahoe donor and KDK reported as `25G429`. This is a **different
  input build** from our checked `25G342` HAO/X299 candidate.

These are tester-supplied starting facts, not verified HAO 26B131 results.
The earlier NullMoth boot's loaded accelerator, WindowServer and black
screen do not identify the cause of the missing display on HAO. In
particular, `CurrentPowerState=0`, absent `AppleDisplay` and an AGDP count
cannot by themselves prove an IOP bridge or connector-policy defect.

## Build starting point

Use the [pinned HAO X299 build record](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md)
for the **HAO source and OS-layer pins only**: Golden Gate `26B131`, Tahoe
`25G342`, HAO Patcher `b3367205d7244fb4289a186cb487fea3f3a40235`
and HAO Runtime `5a7d3fc49758f1555042a5a6f0fb6523a56b124b`. The
[Navi 21 inventory and offline userspace overlay](NAVI21.md) were checked
against that donor build. Obtain Apple inputs locally.

Create a **new Z790/Navi 21 target and assembly** from those source pins.
HAO's generic assembly can seed OS-layer work, but its `qemu_reference`
EFI is not a physical Z790 EFI. The X299 target and published EFI contain
Skylake-X, Radeon VII, X550, USB, NVMe and board-specific assumptions and
must not be deployed to Z790. Use a private copy of the tester's verified
Tahoe Z790 EFI only as a hardware reference. Review its ACPI, USB map,
drivers, kexts, boot arguments and SMBIOS for Darwin 27. Generate HAO's
BootKC-dependent patches, IntelCommpage binding and HaoExec stamp for the
**new image's final BootKC**; offsets from X299 or another image cannot be
reused. Run `plutil` and matching OpenCore `ocvalidate` on the resulting
private EFI before a physical boot.

For the first reproducible build, keep the full `25G342` donor pin. If the
tester instead wants to use local `25G429`, treat it as a new donor variant:
run the [kernel inventory preflight](../tools/navi21_preflight.py) against
that KDK, repeat the cache and userspace extraction, update all HAO input
locks and compare dependencies and hashes. Do not mix the `25G429` overlay
with the `25G342` candidate and call it the same build.

## Information needed before producing the target

1. Confirm the exact motherboard, CPU and BIOS version on working Tahoe.
2. Provide a **sanitised** working Tahoe OpenCore `config.plist`, its
   `ocvalidate` result, and the versions/list of enabled ACPI tables,
   drivers and kexts. Remove serial number, MLB, UUID, ROM and any other
   private identifiers before sharing. Keep the actual EFI private.
3. Confirm which Tahoe `25G342` installer, KDK and cache inputs are
   available. If only `25G429` is available, provide its local KDK
   preflight JSON and use the separate donor-variant route above.
4. Confirm a disposable physical test disk or volume and a known-good
   boot fallback. Do not overwrite any working installation.

## Physical gates, in order

1. Cold boot the HAO `26B131` Z790 image and confirm the exact BootKC,
   SystemKC, booted volume and graphics PCI identity.
2. Confirm attached DisplayPort image, framebuffer/display child and EDID.
   Test HDMI and hotplug separately. A running WindowServer or a reported
   Metal device alone is not a visible-output test.
3. Run render-and-compute readback on the physical RX 6800 XT. Once Metal
   works, run the [read-only RenderBox probe](../tools/navi21_renderbox_probe.m).
4. Test OpenGL, OpenCL, VideoToolbox, sleep/wake and restart as separate
   results. Record each change, boot result and rollback point.

Publish source changes, input pins, redacted diagnostic outputs and failed
as well as passing tests. Keep Apple binaries and private EFI values out of
the repository. Qualification applies to the exact board, card, donor and
Golden Gate build tested.
