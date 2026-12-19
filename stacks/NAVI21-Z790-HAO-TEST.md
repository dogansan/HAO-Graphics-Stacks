# RX 6800 XT / Z790: HAO 26B131 physical test handoff

**Historical hardware and first-test record.** The [single current Z790 build
guide](../ports/z790-navi21/BUILD.md) supersedes the base-first test sequence
formerly listed here. Do not boot or patch the old `final-3` image again.

**Current result:** dogansan reports that the later `navi21-2` HAO `26B131`
image and BootKC-bound EFI passed offline checks and physical transfer to the
ADATA SU630. After the DisplayPort, Language Chooser and storage-isolation
trials, it reached a visible macOS 27 desktop with RX 6800 XT output,
Ethernet and working System Settings. Later physical snapshots restored
Finder/Dock icons, Control Center and smooth Liquid Glass. Metal
shader/readback qualification remains open. See the
[December 19 RenderBox result](../ports/z790-navi21/POST-BOOT.md#4-navi-21-renderbox-physical-result),
the [current build record](../ports/z790-navi21/BUILD.md) and
[post-boot plan](../ports/z790-navi21/POST-BOOT.md). The earlier `final-3`
base image and its `-radvesa` EFI are historical.

This is a meaningful difference from the [X299 build
guide](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md):
that image included the Radeon VII / Vega 20 driver overlay before its
first physical boot. The later Radeon VII RenderBox, OpenGL/OpenCL and
MPSGraph fixes were separate. The first Z790 `final-3` base image lacked
the Navi 21 userspace overlay; the later `navi21-2` image included it and
reached the desktop. That result still needs shader/readback and rendering
qualification before the stack can be described as complete.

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
record the hashes dogansan supplied for the historical base image. The later
Navi 21 [image evidence](../ports/z790-navi21/firstboot/final-evidence-reported-navi21-20261218.json)
and [physical report](../ports/z790-navi21/firstboot/PHYSICAL-BOOT-REPORT.md)
record the subsequent build and boot. They do not prove shader/readback
acceleration. A different board, card, donor or build requires
its own image-specific EFI and kernel repairs.

## Physical gates

The ordered gates now live in [BUILD.md](../ports/z790-navi21/BUILD.md). The
first boot of the incomplete `final-3` image did not reach Finder; the
CryptexFixup EFI trial cleared error 80 and exposed a WindowServer
CoreDisplay abort. A new checked image with Navi 21 integrated from the start
was then built and booted. The remaining work is live GPU qualification and
the desktop fixes in the [post-boot plan](../ports/z790-navi21/POST-BOOT.md).

Publish source changes, input pins and redacted passing and failing
results. Keep Apple binaries and private EFI credentials out of the
repository. Qualification applies only to the exact hardware and build
tested.
