# RX 6800 XT / Z790: HAO 26B131 physical test handoff

**Current result:** dogansan reports that the 100 GiB HAO `26B131`
image, its BootKC-bound EFI and the full physical transfer to his dedicated
ADATA SU630 passed local checks. His [first boot attempts](../ports/z790-navi21/firstboot/PHYSICAL-BOOT-REPORT.md)
reached the Apple logo, then a black screen and automatic reboot. A
successful boot has **not** yet been reported. The installed image is a **base OS candidate**, not a qualified
RX 6800 XT graphics build. Its EFI includes `-radvesa`, and its HAO patch set
has no Navi 21 userspace installation recipe. See the [ordered build and boot
path](../ports/z790-navi21/BUILD-PATH.md) and [steps after the first
boot](../ports/z790-navi21/AFTER-FIRST-BOOT.md).

This is a meaningful difference from the [X299 build
guide](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md):
that image included the Radeon VII / Vega 20 driver overlay before its
first physical boot. The later Radeon VII RenderBox, OpenGL/OpenCL and
MPSGraph fixes were separate. We have built a five-bundle Navi 21
userspace overlay offline, but it has not been installed or tested on this
Z790 image. The base boot therefore cannot be described as a completed
Navi 21 stack.

## Tester-reported hardware and starting facts

- ASUS ROG Maximus Z790 Dark Hero, BIOS 2301; Intel Core i5-14600K.
- Gigabyte RX 6800 XT, PCI `1002:73bf`, revision `0xc1`, subsystem `0x2328`.
  Reported path:
  `PciRoot(0x0)/Pci(0x1,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)`.
- Samsung 3440 x 1440 display on DisplayPort; HDMI is available for a
  separate connector test.
- Wired Intel I226-V Ethernet is the initial network path. The onboard
  BE200 has no verified Golden Gate driver and remains disabled for this
  test.
- The separate earlier NullMoth black-screen boot used `26B123` and cannot
  qualify display output on this HAO `26B131` image.

The source and Apple inputs are pinned to HAO Patcher
`b3367205d7244fb4289a186cb487fea3f3a40235`, Golden Gate `26B131` and
Tahoe donor `25G342`. The [final evidence](../ports/z790-navi21/firstboot/final-evidence-reported-20261218.json)
and [physical transfer report](../ports/z790-navi21/firstboot/physical-transfer-reported-20261218.json)
record the hashes dogansan supplied. They do not prove a successful boot or
graphics acceleration. A different board, card, donor or build requires
its own image-specific EFI and kernel repairs.

## Physical gates, in order

1. Boot the ADATA once through the firmware's one-time boot picker. The
   byte-verified EFI contains `-radvesa`; dogansan may try a separately
   validated copy without it to probe the normal graphics path first.
   Keep the original EFI and Tahoe as the fallback and record which was used.
   Confirm the booted `26B131` volume, visible DisplayPort image, login and
   Finder. Collect the [read-only first-boot report](../ports/z790-navi21/AFTER-FIRST-BOOT.md#1-confirm-the-base-hao-boot-on-the-adata).
2. On Tahoe, build and hash the [offline Navi 21 userspace
   candidate](../ports/z790-navi21/AFTER-FIRST-BOOT.md#2-build-the-navi-21-userspace-candidate-on-tahoe)
   from the exact `25G342` donor inputs. This does not touch the ADATA.
3. Integrate the GPU candidate through a guarded offline patch of the ADATA
   from Tahoe/Recovery if that route can be qualified; a fresh 100 GiB image
   is the fallback, not an automatic requirement. Compare the booted X6000
   kernel members and userspace paths and verify dependencies and signatures.
   Rebuild affected collections/cache and rebind OpenCore repairs if the
   BootKC changes. Preserve the working base snapshot and EFI as rollback.
   There is no published, verified one-command GPU installation yet.
4. Boot the GPU candidate without `-radvesa`. Confirm physical DisplayPort
   and HDMI output, framebuffer and `AppleDisplay` attachment, a Metal
   shader compile, render and compute readback. A loaded accelerator or
   `Metal: Supported` label alone is insufficient.
5. Run the [Navi 21 RenderBox probe](../tools/navi21_renderbox_probe.m) on
   the physical card, then test OpenGL, OpenCL, VideoToolbox, sleep/wake,
   restart, Dock, Settings and long uptime as separate results.

Publish source changes, input pins and redacted passing and failing
results. Keep Apple binaries and private EFI credentials out of the
repository. Qualification applies only to the exact hardware and build
tested.
