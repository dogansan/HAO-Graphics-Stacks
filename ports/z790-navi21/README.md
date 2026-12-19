# Z790 / RX 6800 XT HAO port: source and EFI build path

The [single current build guide](BUILD.md) records dogansan's completed
Navi 21 image audit, guarded ADATA transfer and first physical boot reports.
After the Language Chooser fix and storage isolation for setup, dogansan
reports reaching a macOS 27 desktop with visible RX 6800 XT output, Ethernet
and working System Settings. The first-boot report enumerates Metal 3, the
Navi 21 graphics accelerator and an online AppleDisplay; shader compilation
and GPU render/compute readback still need separate tests. A later post-setup
boot succeeded with all three NVMe drives active. Subsequent ADATA snapshots
restored Finder navigation and the Control Center panel; the two physically
tested [RenderBox stages](RENDERBOX-TRIAL.md) plus per-user icon-cache recovery
restored Finder/Dock/app icons, network/Wi-Fi menu bar graphics, the live
Calendar tile and smooth Liquid Glass in dogansan's reported test. See the
[post-boot record](POST-BOOT.md) and [installed-hash evidence](../../evidence/navi21-z790-renderbox-physical-20261219.json).
The prior base-first image and later GPU-patch plan are historical.

**Start with [BUILD.md](BUILD.md).** The [detailed historical build
record](BUILD-PATH.md) supplies earlier commands and evidence. This page
describes the port's source and hardware context.

**Experimental HAO Golden Gate on Z790.** Dogansan built the corrected
`26B131` Navi 21 image and transferred it to the dedicated ADATA SU630 with
full physical readback, APFS growth and an exact EFI comparison. The first
physical Navi 21 boot reached userspace but had a black DisplayPort output.
After `agdpmod=pikera` was added to the ADATA EFI, DisplayPort came online.
The later isolated boot reached the desktop; accelerated RX 6800 XT
shader/render/compute readback has not yet been reported. The RenderBox UI
results above are separate physical trials. The earlier cryptex and CoreDisplay
failures belong to the [historical first image](BUILD-CORRECTION-20261218.md).

**First-boot handoff:** The [complete sanitized first-boot
source and handoff](firstboot/README.md) now include the seven-kext candidate,
private-identity generator, 33 provisional Z790 reasons, exact retained-kext
file hashes, input-row inventory, guarded image-only launcher and final EFI
comparison. Static OpenCore and HAO configuration checks pass. The original
Tahoe-reference audit below remains useful for explaining what was removed;
its 67 missing reasons and 17 kext gaps do **not** describe the new candidate.

This port targets dogansan's ASUS ROG Maximus Z790 Dark Hero, Core i5-14600K,
and Gigabyte RX 6800 XT (`1002:73bf`, revision `c1`). The macOS target is
Golden Gate `27.2.1 (26B131)` with Tahoe `25G342` donor inputs. The separate
[Navi 21 page](../../stacks/NAVI21.md) contains the kernel/userspace inventory,
offline overlay and RenderBox probe. The [test handoff](../../stacks/NAVI21-Z790-HAO-TEST.md)
records the board facts and physical gates.

## Reported hardware summary

This is the currently reported test configuration, following the format of
the [X299 hardware summary](https://github.com/kgp-macPro/HAO-X299#hardware-summary).
Dogansan can complete and correct it before it is treated as a full
reproduction profile. No serial, UUID, ROM or private EFI identity belongs
in a public hardware report.

| Component | Z790 test configuration | Evidence status |
| --- | --- | --- |
| Motherboard / firmware | ASUS ROG Maximus Z790 Dark Hero, BIOS 2301 | Tester-reported from Tahoe |
| CPU | Intel Core i5-14600K | Tester-reported from Tahoe |
| Memory | 32 GB DDR5, 2 × 16 GB Kingston KF572C38-16; ECC disabled | Tester-reported live Golden Gate summary |
| GPU | Gigabyte Radeon RX 6800 XT, PCI `1002:73bf`, revision `c1`, subsystem `2328` | Tester-reported from Tahoe; physical DisplayPort desktop reported on Golden Gate |
| Display | Samsung Odyssey G85SB, 3440 × 1440 via DisplayPort; System Profiler reported 59 Hz and 30-bit color | Tester-reported live Golden Gate System Profiler output |
| Golden Gate test disk | Dedicated ADATA SU630, 240.1 GB SATA SSD | Physical image transfer and readback reported complete |
| Ethernet | Intel I226-V, PCI `8086:125c`, with AppleIGC | Wired connection reported working on Golden Gate |
| Wi-Fi / Bluetooth | Onboard Intel BE200; connectivity disabled in BIOS for first boot | Wireless operation on Golden Gate not qualified; disabled UI icons remain a separate display test |
| Audio, USB peripherals and other devices | DisplayPort audio through RX 6800 XT; Realtek USB audio; ASM107x hub and several USB peripherals | Tester-reported live Golden Gate summary; individual functions not qualified |
| Other storage | Three mixed-format NVMe drives active in a successful post-setup Golden Gate desktop boot; SATA drives were disconnected for setup | Tester-reported. The successful later boot does not prove that the Language Chooser can complete with those drives active. |
| Boot profile | HAO `26B131`, OpenCore 1.0.5 build path, `MacPro7,1` board profile | Image/EFI checks reported; live EFI was edited after transfer |

The [build guide](BUILD.md) and [post-boot guide](POST-BOOT.md) record exactly
which boot, graphics, interface and filesystem functions are still open.
Post-boot fixes are developed and tested on the working Golden Gate ADATA
installation with recoverable snapshots; Tahoe is the original image-build
host and a fallback. [`AFTER-FIRST-BOOT.md`](AFTER-FIRST-BOOT.md) is an older
record, while `POST-BOOT.md` is the current fix order.

The recipe was prepared for dogansan's machine. Others with the same board,
CPU and GPU family can reproduce the offline checks and try a separate,
recoverable build, but must supply their own identity, EFI binaries and Apple
inputs. BIOS version, GPU PCI path, ACPI namespace, USB map and connector
routing must be checked on each machine; matching parts alone do not prove
that the resulting image will boot or accelerate the GPU. The final image
builder remains bound to the reviewed Z790 recipe and Tahoe host; the ADATA
writer is pinned to dogansan's exact disk and image. See the
[reuse boundary](BUILD.md#reuse-boundary) before adapting either command.
The [adaptation map](ADAPTATION.md) lists the scripts and checks to review
for a different computer, build volume or destination disk.

The [historical offline steps](STEP-BY-STEP.md) cover the pinned
HAO source, public handoff verification, local EFI generation, checksum
locking, base-EFI validation and the remaining gates before a physical test.
The [configuration audit ledger](CONFIG-AUDIT-20261216.md) itemizes the
inherited Tahoe entries that must be resolved before an image build.

**BE200 Wi-Fi remains a separate port.** KGP's
[AirportItlwm-Tahoe](https://github.com/kgp-macPro/AirportItlwm-Tahoe)
supports BE200 on Tahoe with OCLP-CustoMac's matching Ventura Legacy wireless
root patches. Neither dependency has been brought up and verified on Golden
Gate. The supplied Tahoe EFI contains a disabled, Darwin-26-limited
`AirportItlwm.kext` entry and additional inherited Wi-Fi settings; dogansan
reports no loaded Wi-Fi kext on his current Tahoe boot. It does
not establish a working BE200 path for the HAO Z790 candidate. See the
[Wi-Fi audit](CONFIG-AUDIT-20261216.md#be200-wi-fi-is-a-separate-golden-gate-port)
before carrying over any Wi-Fi setting. The first boot and graphics tests
must be possible without BE200 Wi-Fi.

## Available now

- [`hao-source-26b131.patch`](hao-source-26b131.patch) adds the experimental
  `z790_navi21` HAO target, assembly, patch set and a checksum-locked
  `board_reference` EFI input to pinned HAO Patcher commit
  `b3367205d7244fb4289a186cb487fea3f3a40235`. It also adds focused
  source tests. The patch applies cleanly to that commit; source tests pass.
- [`make_reference.py`](make_reference.py) stages a sanitized Z790 Tahoe
  hardware reference from the user's **own** working Tahoe EFI and a selected
  clean Tahoe config. It copies only enabled ACPI, driver and kext paths,
  replaces the OpenCore core with the pinned 1.0.5 RELEASE archive, adds the
  inspected `25G342` APFS driver, removes known MOD-only false-valued fields,
  replaces serial, MLB, ROM and UUID values throughout `PlatformInfo` with
  fixed placeholders, removes the supplied Bluetooth controller information,
  and runs the matching `ocvalidate`. It never copies alternate config files.
  Its output is a reference for HAO's image builder, not a finished HAO EFI.
- [`reference/EFI/OC/config.plist`](reference/EFI/OC/config.plist) and the
  [ACPI tables and disassemblies](reference/) are a **derived, sanitized
  reference** from the EFI and ACPI handoff originally supplied by dogansan.
  They are published with his consent. The [25G429 KDK report](reference/evidence/navi21-kdk-report-25G429.json)
  is tester-reported donor evidence; the HAO recipe currently targets the
  separate `25G342` donor set. File hashes are in
  [`reference/manifest.json`](reference/manifest.json).
- [`firstboot/`](firstboot/README.md) contains the updated candidate and
  source for every local transformation and the later image/EFI checks.

The original EFI archive, alternate configs, third-party kext and driver
binaries, Apple donor binaries and personal identifiers are not included.
The public `reference/EFI/OC` tree is therefore **not a complete or bootable
EFI**; use the local generator and the documented HAO build steps to assemble
one from properly sourced inputs.

## Inherited settings that still need review

The updated supplied Tahoe config includes dogansan's reported four-path
Gen5 NVMe ASPM-off properties and passes OpenCore 1.0.5 `ocvalidate`. It
still mixes `MacPro7,1` in `PlatformInfo/Generic` with
`Mac15,14` in other PlatformInfo sections. It also retains an older
`Intel Core i9-14900K` display override although the tester reports an
`i5-14600K`. These values were preserved in the published reference so the
handoff can be audited accurately. They need a board-specific decision before
physical HAO testing. Several enabled kexts are limited to Darwin 26, and
the retained Tahoe kernel patches have not been rebound to the Golden Gate
BootKC. Do not copy this config directly onto a boot volume.

## Reproduce the offline EFI check

Obtain OpenCore `1.0.5` RELEASE, its matching `ocvalidate`, and the Tahoe
`25G342` `apfs_aligned.efi` locally. The script checks the archive and APFS
driver against their recorded SHA-256 values. Supply a working Tahoe EFI for
the **same board**, with a clean Tahoe `config.plist`; the A2X/NullMoth test
config is rejected. Run from this repository:

```sh
python3 ports/z790-navi21/make_reference.py \
  --source-efi /path/to/your/EFI \
  --config /path/to/clean-Tahoe-config.plist \
  --opencore /path/to/OpenCore-1.0.5-RELEASE.zip \
  --apfs-driver /path/to/25G342/apfs_aligned.efi \
  --ocvalidate /path/to/OpenCore-1.0.5/ocvalidate \
  --out /path/to/private/z790-reference
```

The private output has `EFI/` and `manifest.json`. On the inspected handoff,
it contained 456 files, all enabled paths were present, and OpenCore 1.0.5
`ocvalidate` reported no issues. These checks cover file presence, hashes and
OpenCore schema; they do not prove a boot or Darwin-27 kext compatibility.

Apply the HAO patch in a clean checkout of the pinned HAO commit. Put the
reference at the `z790_navi21_reference_efi` row's `store/` path and use
`pipeline/lock.py seal` to record your own reference's content hash. The
checked-in hash is for the inspected private reference; a different board
or local kext set needs its own hash. `pipeline/stages/build-efi.py` then
generates the base EFI and enables `apfs_aligned.efi`. HAO's `hao-opencore`
step must subsequently bind its repairs, IntelCommpage and HaoExec to the
**final image's own BootKC**. The resulting image and EFI must be tested
together, with an independent boot fallback.

## Current physical and graphics gates

The older Tahoe reference had 67 unexplained elements and 17 kext
provenance gaps. The [seven-kext first-boot candidate](firstboot/README.md)
records 32 **provisional** board reasons; its final BootKC repairs and EFI
were bound and checked with dogansan's `final-3` image. The physical transfer
passed; the first physical boot reached WindowServer, which aborted in
CoreDisplay. The Navi 21 overlay has not been installed in that image. A VM
cannot qualify physical DisplayPort output or Metal readback on the RX 6800 XT.

The later `navi21-2` image integrated that overlay and reached a visible
desktop. Follow the [current build record](BUILD.md) and
[post-boot plan](POST-BOOT.md): measure Metal shader compilation and readback,
restore the desktop and filesystem functions in separate trials, and then
adapt RenderBox for Navi 21. Display output is reported; complete graphics
qualification is still open.
