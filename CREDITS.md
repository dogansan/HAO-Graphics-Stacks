# Credits and provenance

- **KGP / HAO-X299:** Radeon VII adaptation, the two HAO helper binaries,
  physical X299 testing and the build-specific documentation in this repo.
  Development, source review and documentation were carried out with **Codex**.
- **lythka and HAO contributors:** [HAO Patcher](https://github.com/lythka/hao-patcher)
  and [HAO Runtime](https://github.com/lythka/hao-runtime), the translation
  foundation used by the X299 project, and the [HD 4000 implementation](stacks/INTEL-IGPU.md#intel-hd-graphics-4000-ivy-bridge)
  physically tested on MacBookPro9,2. Their code is not relicensed here.
- **litemint09:** [Kaby Lake HD Graphics 630 ProDesk port](https://github.com/Litemint09/HaoPatcher-HP-Prodesk-400-G3-Mini),
  source scripts, diagnostic record and visible-desktop report; also his
  [Broadwell HD 5500 HAO generic-boot walkthrough](https://github.com/Litemint09/HowTo-Hao-Patcher).
- **NullMoth Systems:** [Liberator](https://github.com/nullmoth/liberator)
  informed the RenderBox comparison. NullMoth's
  [Navi 22/24 and RDNA 3 work](https://github.com/nullmoth/nvidia-macos-driver)
  is linked as upstream porting research; it is not packaged here as an
  HAO-tested driver. Its own licence and required notice apply to any later
  import.
- **RX4Darwin contributors:** [AMDRadeonRDNA4](https://github.com/RX4Darwin/AMDRadeonRDNA4.kext)
  is linked as the RDNA 4 source and as a base for NullMoth's RDNA 3 research.
  It is not packaged here as an HAO-tested driver and retains its own licence.

Apple driver and framework inputs are obtained by each user from their own
matching macOS installation. No Apple graphics binaries are included here.

GitHub's **Contributors** panel lists commit authors automatically. It is not
the full provenance or credits list; use this page for the latter.
