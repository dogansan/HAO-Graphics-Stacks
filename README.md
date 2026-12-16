# HAO Graphics Stacks

Discrete AMD graphics for the [HAO-X299 Golden Gate project](https://github.com/kgp-macPro/HAO-X299).
This separate repository collects **HAO-specific graphics work** and physical
test results. An upstream driver is not an HAO driver merely because its
source is linked here. Only the Radeon VII helpers have a physical HAO X299
result today. Other cards are porting targets, not installable HAO packages.

For maintenance and contributions, see [UPDATING](UPDATING.md) and
[CONTRIBUTING](CONTRIBUTING.md). Every PR receives an offline manifest, licence
and checksum check; hardware claims require a separate human review.

| Card family | Get the driver or input | HAO Golden Gate result |
| --- | --- | --- |
| Radeon VII | [Source and tested helper binaries](drivers/radeon-vii-26b131/README.md) and [full X299 build path](stacks/RADEON-VII.md) | **Physically tested** on our X299; local Apple Vega 20 driver inputs required. |
| RX 580/590; Vega 56/64; RX 5700/5700 XT; RX 6600/6600 XT/6650 XT | [Apple Tahoe donor route](stacks/APPLE-DONOR.md) | Donor IDs inspected; these cards are **not HAO-tested**. |
| RX 6800/6800 XT/6900 XT/6950 XT | [Navi 21 offline userspace overlay](stacks/NAVI21.md), [Z790 HAO source/EFI build path](ports/z790-navi21/README.md) and [reproducible first-boot source](ports/z790-navi21/firstboot/README.md) | `1002:73bf` kernel donor and userspace candidate checked offline; Z790 first-boot EFI passes static validation, but no installed or HAO-tested RX 6800 stack. |
| RX 6700/6750; RX 6400/6500 | [NullMoth Navi 22/24 source](stacks/NAVI22-24.md) | Experimental upstream source; **not HAO-tested**. |
| RX 7000 series, including RX 7700 XT and RX 7800 XT (Navi 32) | [NullMoth RDNA 3 port and RX4Darwin source](stacks/RDNA3.md) | Experimental upstream source; **not HAO-tested**. Navi 32 still has an upstream Vulkan table gap. |
| RX 9060/9070 families | [RX4Darwin releases and source](stacks/RDNA4.md) | Upstream has its own hardware results; **not HAO-tested**. |

## The simple path for a tester

1. If your card is Radeon VII, use its package with the matching
   [HAO-X299 build guide](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md)
   and your own Apple donor inputs.
2. For another card, read its page as a **porting brief**. Obtain the pinned
   upstream source and make the macOS 27.2.1 / HAO compatibility changes on a
   separate, recoverable installation. This repository does not supply a
   universal EFI or claim that upstream binaries boot Golden Gate.
3. If you develop and physically test a card, send source, a reproducible
   build and a redacted [hardware report](CONTRIBUTING.md) by PR. After review,
   its exact card/build result can be listed under [tested](tested/README.md).

The Radeon VII directory contains our **finished x86_64 helper binaries**,
their hashes and exact scope. They do not replace Apple's Vega 20 driver, so
the complete local graphics stack still needs the owner's Apple donor inputs.
Other cards currently link to their original authors; their driver binaries
have not been qualified on HAO Golden Gate. A future HAO-specific package
will include source and build instructions in Git, with the corresponding
binary and hashes in a release only after a physical result and a
component-by-component licence review. Candidate research may be recorded
here before hardware validation, always labelled as such.

## Scope and licences

This repository covers discrete AMD cards, not Ryzen APUs or integrated laptop
graphics. Our original documentation and helpers are [MIT-licensed](LICENSE).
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
  foundation for the X299 project.
- **NullMoth Systems:** [Liberator](https://github.com/nullmoth/liberator)
  informed our RenderBox comparison; its separate GPU research is linked as
  an upstream porting candidate.
- **RX4Darwin contributors:** [AMDRadeonRDNA4](https://github.com/RX4Darwin/AMDRadeonRDNA4.kext)
  is linked as upstream RDNA 4 work and porting research.

The upstream projects' own licences and notices continue to apply. See
[credits and provenance](CREDITS.md) and [third-party notices](THIRD-PARTY.md)
for the exact source boundaries.
