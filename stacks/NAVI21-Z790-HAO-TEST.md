# RX 6800 XT / Z790: HAO 26B131 test handoff

**Preparation only. No Z790 HAO image, EFI or accelerated RX 6800 XT result
is published here.** This plan is for a separate, recoverable HAO test
installation. The existing Tahoe and other Golden Gate installations remain
untouched.

The [Z790 source and EFI build path](../ports/z790-navi21/README.md) and its
[step-by-step offline guide](../ports/z790-navi21/STEP-BY-STEP.md) now
provide an HAO source patch and a local hardware-reference generator. The
private reference and its HAO base EFI pass OpenCore 1.0.5 static validation;
neither is a complete boot-qualified HAO EFI.

## Tester-reported hardware

- Gigabyte RX 6800 XT, PCI `1002:73bf`, revision `0xc1`, subsystem `0x2328`.
- Reported PCI path: `PciRoot(0x0)/Pci(0x1,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)`.
- Samsung 3440 x 1440 display on DisplayPort; HDMI is available for a
  separate connector test.
- ASUS ROG Maximus Z790 Dark Hero, BIOS 2301, and Intel Core i5-14600K, as
  corrected by the tester using `machdep.cpu.brand_string`.
- Working Tahoe donor and KDK reported as `25G429`. The tester reports that
  `navi21_preflight.py` passed on the KDK. We inspected the private JSON:
  it contains eight x86_64-capable bundle records, with `1002:73bf` matches
  in the accelerator, framebuffer and hardware services. The KDK itself
  was not supplied, so its hashes have not been independently reproduced
  here. All eight reported executable hashes differ from our `25G342` KDK.

These are tester-supplied starting facts, not verified HAO 26B131 results.
The earlier NullMoth boot's loaded accelerator, WindowServer and black
screen do not identify the cause of the missing display on HAO. In
particular, `CurrentPowerState=0`, absent `AppleDisplay` and an AGDP count
cannot by themselves prove an IOP bridge or connector-policy defect.

## Build starting point

The tester confirmed that there is **no bootable HAO `26B131` image on this
Z790 board**. The previously described accelerated black-screen boot used
the separate NullMoth `26B123` test bed; its binaries and observations can
inform the comparison but do not establish an HAO Z790 image. A separate
HAO source checkout now contains the experimental `z790_navi21` target,
assembly, generated patch set and `docs/z790-navi21-offline.md` build-gate
record.
The target's source checks pass, but its profile deliberately excludes Navi
userspace installation until that integration is validated. It has not
produced a bootable image.

Use the [pinned HAO X299 build record](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md)
for the **HAO source and OS-layer pins only**: Golden Gate `26B131`, Tahoe
`25G342`, HAO Patcher `b3367205d7244fb4289a186cb487fea3f3a40235`
and HAO Runtime `5a7d3fc49758f1555042a5a6f0fb6523a56b124b`. The
[Navi 21 inventory and offline userspace overlay](NAVI21.md) were checked
against that donor build. Obtain Apple inputs locally.

The new Z790/Navi 21 target and assembly use those source pins.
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

1. The private **sanitised** Tahoe `config.plist` was parsed and passed
   `plutil -lint`. Its GPU device path and `73bf` properties match the
   reported card. Both enabled ACPI AML files and their disassemblies were
   received and structurally inspected. The Wi-Fi table injects ARPT; the
   composite board table includes CPU and GPU bridge branches. Their runtime
   effect still needs comparison with the board's IORegistry/DSDT. Three
   enabled Tahoe kernel patches have no Darwin upper limit; verify their
   bytes and purpose against the new BootKC rather than carrying them
   forward blindly. Several enabled Tahoe kext entries have `MaxKernel`
   below Darwin 27 and will not load in that configuration.
2. The tester reports OpenCore 1.0.9 MOD, but ran `ocvalidate` 1.0.8 MOD.
   Obtain the validator matching the actual bootloader build and rerun it
   on the final private EFI. Keep serial number, MLB, UUID, ROM and raw EFI
   files private.
3. Confirm whether matching `25G342` installer, KDK and cache inputs are
   available; otherwise follow the separate `25G429` donor-variant route
   above. The received `25G429` JSON alone does not qualify its userspace
   overlay or the full HAO donor set.
4. The tester offers an approximately 130 GB APFS volume in the same NVMe
   container as working Tahoe. The existing HAO assembler and X299 deploy
   path accept a new raw image or **whole disk**, not an existing APFS
   volume. Do not run either deployment command against that NVMe. For the
   planned test, develop and validate a volume-only restore method with an
   independent boot fallback first; the offered USB flash drive is not the
   selected test target.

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
