# Z790 / RX 6800 XT: canonical Golden Gate installation line

This is the single entry point for reproducing dogansan's ASUS ROG Maximus
Z790 Dark Hero / i5-14600K / Gigabyte RX 6800 XT HAO build. Follow the
numbered stages in order. The linked pages contain the exact commands and
input checks; [INPUT-PRODUCTION.md](firstboot/INPUT-PRODUCTION.md) records
the chronological attempts and is not a second procedure to execute.

**Current stop point:** dogansan reports that the 100 GiB HAO `26B131`
image and its EFI were built, checked, and written to the dedicated ADATA
SU630 with full readback. His [first physical boot report](firstboot/PHYSICAL-BOOT-REPORT.md)
describes an Apple logo, then a black screen and automatic reboot. The
subsequent [verbose attempt](firstboot/PHYSICAL-BOOT-REPORT.md#verbose-attempt-os-cryptex-authentication-fails)
reached PID 1 and then failed OS cryptex authentication with
`Authentication error (80)` before an orderly reboot. The next step on his
already written ADATA is the [checked EFI-only CryptexFixup trial](firstboot/CRYPTEX-EFI-TRIAL.md). Neither a booted
Z790 desktop nor an installed Navi 21 graphics stack has been reported.
Do not describe this path as end-to-end qualified.

## Fixed inputs and completed stages

| Stage | Reproduce using | Dogansan's reported evidence |
| --- | --- | --- |
| 1. Pin HAO and prepare a private Z790 EFI reference | [Source and EFI Steps 1–4](STEP-BY-STEP.md#1-get-the-two-exact-source-trees), then the [seven-kext first-boot reference](firstboot/README.md#reproduce-the-offline-first-boot-check). | HAO `b3367205d7244fb4289a186cb487fea3f3a40235`, Golden Gate `26B131`, Tahoe donor `25G342`, OpenCore `1.0.5`; source checks and `ocvalidate` passed. |
| 2. Produce and verify the HAO input store | Follow the producer sequence linked from [the build path](BUILD-PATH.md#start-from-a-working-tahoe-installation-on-this-board), stages 3–5. Stop on any missing or mismatched row. | 25 core rows matched; Z790 BootKC repairs and binding self-test passed. [Bootstrap](firstboot/bootstrap-report-20261217.json) and [repair](firstboot/kernel-repair-report-20261218.json) reports. |
| 3. Assemble the final file image and its bound EFI | Run the [guarded final builder](BUILD-PATH.md#rebuild-from-a-verified-store) once all input rows pass. Use a fresh attempt name; keep earlier attempts as evidence. | `final-3` produced a 100 GiB image, SHA-256 `0bfe999144168dcbf3dff14daf260c9aaf0ef4cc32c68d8679eeb6020e9aacc6`. [Final evidence](firstboot/final-evidence-reported-20261218.json). |
| 4. Transfer to a dedicated whole disk | Run the [read-only target inspection](BUILD-PATH.md#read-only-adata-write-preflight-on-dogansans-tahoe-host), then the [guarded writer](BUILD-PATH.md#write-the-final-image-to-the-dedicated-adata) against the re-identified ADATA SU630. | 100 GiB physical readback, GPT relocation, APFS growth and 428 byte-identical EFI files passed. [Transfer report](firstboot/physical-transfer-reported-20261218.json). |

**For a new build, the initial EFI must include the pinned CryptexFixup 1.0.5 bundle, its enabled OpenCore entry, `-crypt_force_avx` and diagnostic `-v`. The candidate builder and both image builders now check these before producing a boot candidate. The original `final-3` image predates this correction and remains historical; its already written ADATA uses the [EFI-only trial](firstboot/CRYPTEX-EFI-TRIAL.md).**

The public reference contains sanitized board material; each owner supplies
their own private SMBIOS values, Apple donor files and third-party EFI
binaries. Exact build pins, hashes and source changes are checked in the
linked procedures. Other boards require their own hardware audit and
BootKC-bound EFI; the ADATA target identity and disk number are never reused
from another machine or boot.

## Next stage: diagnose the OS cryptex authentication failure

Review the [verbose boot report](firstboot/PHYSICAL-BOOT-REPORT.md#verbose-attempt-os-cryptex-authentication-fails).
Dogansan confirmed that the first four attempts used the byte-verified EFI;
the fifth added only `-v` and kept `-radvesa`. The Z790 EFI omitted
`CryptexFixup.kext` and `-crypt_force_avx`, while HAO's generic and our X299
path include them for the modified OS cryptex. This is a plausible explanation
for the observed authentication error 80. Prepare and validate a reversible
**EFI-only** test using the pinned OCLP CryptexFixup 1.0.5 payload before
considering another 100 GiB image write. Use the edited config's SHA-256,
boot arguments and SIP/Secure Boot settings recorded in the
[boot report](firstboot/PHYSICAL-BOOT-REPORT.md). Retain the original ADATA
config and Tahoe EFI as rollback. The corrected EFI has not yet been tested
on this Z790. Follow the [checked EFI-only trial](firstboot/CRYPTEX-EFI-TRIAL.md);
the corrected public config template is included there, while the tester's
private SMBIOS and image-bound kexts remain on his own EFI.

`-radvesa` disables Radeon acceleration. The observed failure happens while
PID 1 is authenticating the OS cryptex, before WindowServer or the Navi 21
driver can be evaluated. Graphics integration remains the next stage after
the base system reaches a shell.

## GPU stage: public installation command pending physical evidence

The [five-bundle Navi 21 userspace builder](AFTER-FIRST-BOOT.md#2-build-the-navi-21-userspace-candidate-from-the-pinned-donor-files)
already produces a checked **offline candidate** from the pinned `25G342`
donor. It can run on Golden Gate if the inputs and tools are accessible.
It does not modify the installed system. The accompanying
[read-only installed-file audit](AFTER-FIRST-BOOT.md#2-build-the-navi-21-userspace-candidate-from-the-pinned-donor-files)
compares that candidate against the actual System root before any GPU write.
HurricanX's RX 6900 XT result also
gives us a concrete Golden Gate compiler-file comparison; the first-boot
report records the installed `libGPUCompilerImplLazy.dylib` hash.

**There is no GPU installation command to run yet.** The maintainers will
use the first-boot report to identify the installed X6000 kernel members,
userspace paths and compiler file. We will then publish **one** guarded,
hash-checked installation procedure with its rollback and verification
record. HAO's ordinary `patch --live` refuses bundle paths under
`System/Library/Extensions`; therefore an unreviewed live copy is not that
procedure. The selected route may be a checked GG snapshot installer or an
offline install; it will be fixed in this page before asking dogansan or
other owners to run it. Do not mix experiments into the verified base EFI.

The GPU acceptance run must show visible display attachment, shader
compilation and real render/compute readback on dogansan's RX 6800 XT.
OpenGL, OpenCL, VideoToolbox and hotplug are recorded separately. **Only
after** basic acceleration works do we run the [Navi 21 RenderBox
probe](../../stacks/NAVI21.md#renderbox-and-card-coverage). The Radeon VII
RenderBox fix is not part of the first Navi 21 install; a Navi-specific
change is added only if the physical probe shows that it is needed.

## Completion rule

Mark this line reproducible only when the chosen GPU installer source,
input hashes, installed-file manifest, rollback, exact EFI/BootKC relation
and physical test results are published here, and a fresh checkout can
follow the numbered stages without private corrective commands. Until
then the completed base-image stages and the pending GPU stage remain
explicitly separate.
