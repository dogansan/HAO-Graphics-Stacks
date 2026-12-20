# HAO Graphics Stacks

[![Technical illustration of three GPU generations feeding a layered graphics stack and Golden Gate display](artwork/graphics-stacks-cover.png)](artwork/graphics-stacks-cover.png)

*Illustrative cover artwork for the graphics library. Card-by-card test status is documented below.*

Graphics sources and test results for the [HAO-X299 Golden Gate project](https://github.com/kgp-macPro/HAO-X299)
and other HAO machines.
This separate repository collects **HAO-specific graphics work** and physical
test results. An upstream driver is not an HAO driver merely because its
source is linked here. The Radeon VII helpers have a physical result on our
X299; Intel results are attributed to their original testers. This repository
does not provide an installable EFI for every listed GPU.

## Featured physical milestone: Z790 with RX 6800 XT

Dogansan reports reaching the **Golden Gate 27.2.1 (`26B131`) desktop on
physical Z790 hardware** using the HAO image built with this repository's
five-bundle Navi 21 userspace candidate. The guarded image transfer passed
readback and EFI checks. RX 6800 XT DisplayPort output, Ethernet and System
Settings work in his reported boot. His first-boot report shows Metal 3 in
System Profiler, loaded X6000 kexts and an IORegistry graphics accelerator;
Later physical probes report successful Metal render/compute readback,
OpenCL compilation/readback, accelerated OpenGL contexts and H.264/HEVC
VideoToolbox encode sessions. In later Golden Gate snapshots, Finder navigation and the Control
Center panel work; its disabled Wi-Fi/Bluetooth controls are visible. An
`msdos` EFI volume auto-mounted, one exFAT volume passed read/write and eject,
and the physical RX 6800 XT RenderBox probe passed explicit destination-copy
readback (`0/256` mismatches) while native framebuffer read failed
(`256/256`). **Two later physical RenderBox stages succeeded:** the
IconServices-only trial plus per-user cache recovery restored Finder, Dock
and application icons; the broader XID `11402` trial brought back the
network/Wi-Fi menu bar icon and dropdown, the live Dock Calendar icon and
Liquid Glass in the initial spot test. He subsequently reported Finder/Dock
flicker during some operations that persists until reboot. [Dogansan's reported hashes
and snapshot results](evidence/navi21-z790-renderbox-physical-20261219.json)
are recorded separately. A subsequent OpenCL overlay and MPSGraph heap
adapter enabled the reported Geekbench 7 Metal (126,800) and OpenCL runs;
licensed NTFS/extFS drivers mounted volumes in Finder. See the
[post-boot qualification report](evidence/navi21-z790-qualification-20261219.md)
for exact test scope and installed hashes. Full widget and long-uptime
testing, sustained video work, the persistent flicker and reproducible source
for those later local adaptations remain open.

**[Z790 / RX 6800 XT build and installation guide](ports/z790-navi21/BUILD.md)**
· **[post-boot fix plan](ports/z790-navi21/POST-BOOT.md)**
· [physically tested RenderBox stages and icon-cache recovery](ports/z790-navi21/RENDERBOX-TRIAL.md)
· [reported hardware summary](ports/z790-navi21/README.md#reported-hardware-summary)
· [Navi 21 graphics stack evidence](stacks/NAVI21.md)

The Z790 route complements the [X299/Radeon VII build guide](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md).
The HAO foundation is shared; board EFI, GPU donors, image checks and
physical results remain separate. This report is a successful physical boot
and a reported physical graphics qualification for one RX 6800 XT. The later
OpenCL and MPSGraph changes still need publishable source and build records.

For maintenance and contributions, see [UPDATING](UPDATING.md) and
[CONTRIBUTING](CONTRIBUTING.md). Every PR receives an offline manifest, licence
and checksum check; hardware claims require a separate human review.

## Graphics cards and test status

This index links each GPU family to its available material and summarizes
its status for **HAO Golden Gate `26B131`**. A physical result
applies only to the named card and machine. An **offline candidate** has been
built and checked as files but has not booted on that GPU; a **source
candidate** or upstream reference is earlier research. The rows follow AMD
generations first, then Intel HD graphics. Check each card page for exact PCI
IDs, inputs and remaining tests before using its material.

The [pinned KDK PCI-binding audit](docs/AMD-KERNEL-PCI-BINDING.md) now checks
the RX 6600 `73ff`, selected Polaris and Vega 10 IDs as stock matches. It
also supplies **offline, opt-in personality edits** for Navi 21 `73af` and
`73a5` at the correct HAO build stage. A PCI match is not a successful boot
or graphics test.

The [shared Navi 21 source candidate](stacks/NAVI21-SHARED-RENDERBOX.md)
covers the effective IDs selected for RX 6800, RX 6800 XT, RX 6900 XT and
RX 6950 XT **as a guarded RenderBox trial**. The PCI audit and each card's
board-specific image remain separate steps; dogansan's RX 6800 XT result
does not qualify the other models.

| GPU | Source and implementation | HAO Golden Gate result |
| --- | --- | --- |
| Polaris RX 560/570/580 (`67df`, `67ef`, `67ff`, `67e3`) | [Bronze/X4000 userspace and HAO role](stacks/POLARIS.md), [offline role procedure](docs/AMD-LEGACY-HAO-ROLE.md), guarded RenderBox source | **Offline candidate:** five-bundle userspace and HAO extensions role built and checked locally. A board-specific image, physical display, GPU acceleration and RenderBox remain untested. |
| RX Vega 56/64 (`1002:687f`, Vega 10) | [X5000 userspace and HAO role](stacks/VEGA10.md), [offline role procedure](docs/AMD-LEGACY-HAO-ROLE.md), guarded RenderBox source | **Offline candidate:** five-bundle userspace and HAO extensions role built and checked locally. A board-specific image, physical display, GPU acceleration and RenderBox remain untested. Radeon VII is a separate Vega 20 result. |
| Radeon VII | [Source and tested helper binaries](drivers/radeon-vii-26b131/README.md) and [full X299 build path](stacks/RADEON-VII.md) | **Physically tested** on our X299; local Apple Vega 20 driver inputs required. |
| RX 5700/5700 XT | [Apple Tahoe donor route](stacks/APPLE-DONOR.md) | Donor IDs inspected; these cards are **not HAO-tested**. |
| Navi 23 RX 6600/6600 XT (`1002:73ff`) | [X6000 offline userspace and guarded RenderBox source candidate](stacks/NAVI23.md), [stock PCI-binding audit](docs/AMD-KERNEL-PCI-BINDING.md) | **Offline candidate only:** matching Tahoe accelerator, framebuffer and hardware-service personalities audited and five-bundle X6000 userspace built locally. No HAO role/image, EFI, physical display or RenderBox result. Other Navi 23 IDs need separate checks. |
| RX 6800 XT (`1002:73bf`) on ASUS Z790 Dark Hero | [Integrated Navi 21 candidate and exact Z790 build](ports/z790-navi21/BUILD.md), [post-boot results](ports/z790-navi21/POST-BOOT.md), [RenderBox stages](ports/z790-navi21/RENDERBOX-TRIAL.md), [later qualification](evidence/navi21-z790-qualification-20261219.md) | **Contributor-reported physical graphics success:** DisplayPort and desktop; RenderBox icons, menu bar graphics and Liquid Glass; Metal render/compute readback and Geekbench 7 Metal; OpenCL compile/readback and Geekbench; accelerated OpenGL contexts; H.264/HEVC hardware encode probe frames. FAT/exFAT tests passed; licensed NTFS/extFS volumes mounted. Finder/Dock flicker can persist until reboot; long-uptime stability and a reproducible OpenCL/MPSGraph source package remain open. |
| Shared Navi 21 source candidate: RX 6800/6800 XT/6900 XT/6950 XT | [Shared PCI-gated RenderBox source candidate](stacks/NAVI21-SHARED-RENDERBOX.md), [Navi 21 stack](stacks/NAVI21.md), [offline PCI-binding trial](docs/AMD-KERNEL-PCI-BINDING.md) | **Offline source trial, not a universal driver package:** `73bf` is already matched by the donor; `73af` and `73a5` have optional personality additions verified on copied KDK kexts. The shared variant has no physical result on other cards. No BootKC or physical `73af`/`73a5` graphics result is claimed. |
| RX 7000 series, including RX 7700 XT and RX 7800 XT (Navi 32) | [NullMoth RDNA 3 port and RX4Darwin source](stacks/RDNA3.md) | Experimental upstream source; **not HAO-tested**. Navi 32 still has an upstream Vulkan table gap. |
| RX 9060/9070 families | [RX4Darwin releases and source](stacks/RDNA4.md) | Upstream has its own hardware results; **not HAO-tested**. |
| Intel HD Graphics 4000 (Ivy Bridge) | [HAO's HD 4000 source and Apple/OCLP input map](stacks/INTEL-IGPU.md#intel-hd-graphics-4000-ivy-bridge) | **Upstream physically tested** by lythka on MacBookPro9,2, `26B131`; no independent test by this repository. |
| Intel HD Graphics 5500 (`8086:1616`, Broadwell) | [litemint09's Golden Gate walkthrough and hardware record](stacks/INTEL-IGPU.md#intel-hd-graphics-5500-broadwell) | **Contributor-reported boot** on an i5-5200U laptop through HAO generic software graphics; no HD 5500 acceleration demonstrated. |
| Intel HD Graphics 630 (`8086:5912`, Kaby Lake) | [litemint09's ProDesk source and test record](stacks/INTEL-IGPU.md#intel-hd-graphics-630-kaby-lake) | **Contributor-reported visible desktop** on one HP ProDesk with the HAO generic image, `26B131`; Metal render/compute qualification remains open. |

The table is an index, not an interchangeable driver or EFI list. The next
section points to the appropriate build or test path for each group.

## The simple path for a tester

1. Find your **effective PCI device ID** in the table above. Check the card's
   revision, any OpenCore spoof and the exact Golden Gate build. Use a
   recoverable test installation and an EFI made for your board.
2. For the two documented physical routes, follow the matching guide:
   [Radeon VII on X299](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md)
   or [RX 6800 XT on Z790](ports/z790-navi21/BUILD.md). Their EFIs and image
   instructions are specific to those machines.
3. For another AMD card, start with the candidate for its exact family:

   - **Polaris RX 560/570/580 or Vega 56/64:** build the
     [offline HAO extensions role](docs/AMD-LEGACY-HAO-ROLE.md) from your own
     matching Tahoe inputs and select it in your board's image recipe. Their
     [KDK PCI personalities already match](docs/AMD-KERNEL-PCI-BINDING.md). No
     physical HAO result has been reported for these roles.
   - **RX 6600/6600 XT (`1002:73ff`, Navi 23):** use the
     [offline X6000 userspace candidate](stacks/NAVI23.md) and its
     [already-matching KDK personalities](docs/AMD-KERNEL-PCI-BINDING.md)
     as starting points. An HAO role, board image and physical test are still needed.
   - **RX 6800, RX 6900 XT or RX 6950 XT (Navi 21):** review the
     [shared, PCI-gated RenderBox source candidate](stacks/NAVI21-SHARED-RENDERBOX.md)
     alongside the [Navi 21 stack record](stacks/NAVI21.md). The existing
     `73bf` driver route is documented there; `73af` and `73a5` now have an
     [optional offline PCI-matching trial](docs/AMD-KERNEL-PCI-BINDING.md)
     that still needs a linked BootKC and hardware test. RenderBox source is not a
     complete driver or EFI. Only dogansan's RX 6800 XT on Z790 has the
     physical result described above for this repository's stack.
4. For [Intel HD graphics](stacks/INTEL-IGPU.md), follow the record for your
   exact generation and machine. HD 4000, 5500 and 630 results are distinct;
   the HD 5500 report has not demonstrated hardware acceleration. RX 7000
   and RX 9060/9070 entries are upstream research references, not HAO builds.
5. After a physical test, send the source, reproducible build steps and a
   redacted [hardware report](CONTRIBUTING.md) by PR. Record display output,
   shader/readback, RenderBox and stability separately. Only the verified
   card/build result can move into [tested](tested/README.md).

The Radeon VII directory contains our **finished x86_64 helper binaries**,
their hashes and exact scope. They do not replace Apple's Vega 20 driver, so
the complete local graphics stack still needs the owner's Apple donor inputs.
Other GPU entries link to their original authors and specify each reported
test scope. A future HAO-specific package in this repository
will include source and build instructions in Git, with the corresponding
binary and hashes in a release only after a physical result and a
component-by-component licence review. Candidate research may be recorded
here before hardware validation, always labelled as such.

## Scope and licences

This repository covers the documented AMD and Intel GPU paths. An Intel
result is specific to its graphics generation and machine; the HD 4000,
HD 5500 and HD 630 paths are not interchangeable. Ryzen APUs remain outside
the documented scope. Our original documentation and helpers are [MIT-licensed](LICENSE).
Each new driver directory retains its own licence and notices. Upstream
driver code, firmware and Apple files retain their own terms; see
[third-party sources and notices](THIRD-PARTY.md). Nothing in this repository
changes the licensing of NullMoth, RX4Darwin or Apple software.

## Credits

- **KGP / HAO-X299:** Radeon VII adaptation, the two HAO helper binaries,
  physical X299 testing and this repository. Development and documentation
  were carried out with **Codex** as an assistant.
- **lythka and HAO contributors:** [HAO Patcher](https://github.com/lythka/hao-patcher)
  and [HAO Runtime](https://github.com/lythka/hao-runtime), the translation
  foundation for the X299 project and the physically tested HD 4000 stack.
- **litemint09:** [Kaby Lake HD Graphics 630 ProDesk port](https://github.com/Litemint09/HaoPatcher-HP-Prodesk-400-G3-Mini),
  its scripts, physical desktop report and follow-up diagnostics.
- **NullMoth Systems:** [Liberator](https://github.com/nullmoth/liberator)
  informed our RenderBox comparison; its separate GPU research is linked as
  an upstream porting candidate.
- **RX4Darwin contributors:** [AMDRadeonRDNA4](https://github.com/RX4Darwin/AMDRadeonRDNA4.kext)
  is linked as upstream RDNA 4 work and porting research.

The upstream projects' own licences and notices continue to apply. See
[credits and provenance](CREDITS.md) and [third-party notices](THIRD-PARTY.md)
for the exact source boundaries.
