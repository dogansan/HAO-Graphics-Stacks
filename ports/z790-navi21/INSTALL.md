# Z790 / RX 6800 XT: Golden Gate installation

**Installation paused. No new disk write or boot is requested.** The [December 18 build correction](BUILD-CORRECTION-20261218.md) is the current plan. The initial `final-3` image omitted the Navi 21 userspace overlay and retained `-radvesa`. Its EFI also omitted CryptexFixup until dogansan's checked EFI-only trial. The trial cleared the OS cryptex error, but [WindowServer then aborted in CoreDisplay](firstboot/PHYSICAL-BOOT-REPORT.md). No Finder or RX 6800 XT acceleration is verified.

## Corrected sequence

1. Reuse the pinned HAO `b3367205d7244fb4289a186cb487fea3f3a40235`, Golden Gate `26B131`, Tahoe donor `25G342`, and dogansan's audited private Z790 reference. Keep private SMBIOS values and Apple-derived binaries local. [Source and EFI preparation](STEP-BY-STEP.md) and [input production](firstboot/INPUT-PRODUCTION.md) record the completed material.
2. On dogansan's working Tahoe system, build and verify the [five-bundle Navi 21 overlay](../../tools/navi21_overlay.py) in a scratch directory. Package it as a new checked extensions input for the Z790 image. The published builder currently lacks this packaging step; it refuses to assemble another final image from the stock extensions row.
3. Generate a **new file-backed image** with the graphics input included from the start. Rebuild and verify collection-dependent repair inputs if the BootKC changes. Bind the EFI to the exact final BootKC. The initial EFI must include pinned CryptexFixup 1.0.5, `-crypt_force_avx`, diagnostic `-v` and no `-radvesa`. Audit the installed bundle hashes, code signatures, kernel members, compiler pairing, EFI manifest and image hash offline.
4. Only after those checks pass, identify the dedicated ADATA SU630 again by its model, size and serial fingerprint. Run the read-only preflight and guarded whole-disk writer. This erases the entire ADATA, not the Samsung or Tahoe drives. Preserve the existing ADATA test and its reports until a checked replacement is ready.
5. Boot once using the firmware's one-time picker. Record DisplayPort output, Finder, driver attachment and a real Metal shader/render/compute test. Test OpenGL, OpenCL, VideoToolbox, RenderBox, hotplug and stability separately. A device name or loaded kext alone is not proof of working graphics.

**Not yet implemented:** The verified overlay-to-HAO donor integration and new image/EFI binding. Until these are in the repository and pass checks on dogansan's Tahoe host, the next whole-disk write is blocked. We will not patch the running Golden Gate system.

## Historical evidence

- [`final-3` file-image record](firstboot/final-evidence-reported-20261218.json): 100 GiB image, SHA-256 `0bfe999144168dcbf3dff14daf260c9aaf0ef4cc32c68d8679eeb6020e9aacc6`. This is the incomplete GPU image, not the next boot candidate.
- [ADATA transfer record](firstboot/physical-transfer-reported-20261218.json): 100 GiB physical readback, APFS growth and 428-file EFI comparison reported by dogansan.
- [Physical boot report](firstboot/PHYSICAL-BOOT-REPORT.md) and [sanitized WindowServer signature](firstboot/windowserver-display-failure-20261218.json): the CryptexFixup trial cleared error 80; subsequent WindowServer starts failed in `CoreDisplay_CreateDisplayForCGXDisplayDevice`.
- [Detailed build record](BUILD-PATH.md), [first-boot handoff](firstboot/README.md) and [post-boot analysis](AFTER-FIRST-BOOT.md) describe the historical base-first work. Their live-patch and GPU-after-Finder instructions are superseded by this offline-image sequence.
