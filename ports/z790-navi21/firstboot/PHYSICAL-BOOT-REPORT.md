# First physical ADATA boot: tester-reported failure

Dogansan reports four attempts to start the dedicated ADATA SU630 UEFI
entry through the firmware's F8 one-time boot picker. Each showed an Apple
logo, then a black screen after about five seconds, followed by a reboot
roughly 10–20 seconds later. The attempted EFI did **not** show verbose
output. A reset of NVRAM before the fourth attempt did not change the result
and removed the Samsung OpenCore entry from the firmware's F8 list.

Dogansan subsequently confirmed that all four attempts used the byte-verified
`final-3` ADATA config (SHA-256
`353e837a3ca0ba032cdb875c0deec570688a3369186634abc69aa77f8675ac62`).
No booted Golden Gate desktop or Navi 21 acceleration has been reported.

## Verbose attempt: OS cryptex authentication fails

Dogansan backed up that config, appended only `-v`, kept `-radvesa`, and
reported that `plutil -lint` and OpenCore 1.0.5 `ocvalidate` passed. He later
reported the edited config SHA-256 as
`56ac8521a4954400c07f2cdf13b87819c4b46875c4b9d4ba51bb39acdee6e97a`,
the boot arguments as `keepsyms=1 -lilubetaall -vsmcbeta -wegbeta
-no_compat_check ipc_control_port_options=0 -radvesa
amfi_get_out_of_my_way=1 amfi_force_policy=8 auxKCAtBoot=false -v`,
`csr-active-config=03080000`, and `SecureBootModel=Disabled`.

Dogansan later supplied local read-only diagnostics: the `final-3`
`assemble.log` reports a newly built, sealed OS cryptex, `UpdatePreboot`
finishing with error 0, and the final image status `assembled`.
`diskutil apfs list` on his Tahoe host shows the expanded ADATA APFS container
with System, Data, Preboot, Recovery and VM volumes. Its physical disk number
had changed again, confirming why the EFI trial must re-identify the ADATA
instead of assuming the previous `diskN`. The outer System volume is reported
`Sealed: No`; that line does not attest or invalidate the separate OS cryptex
seal. Neither text record contains the installed cryptex's ticket/root-hash
comparison from the failed boot. These records do not contradict the
EFI-only CryptexFixup hypothesis.

We reviewed his 24-second phone video locally. Around video time 16.7 seconds,
PID 1 (`launchd` / `libignition`) begins its boot sequence. Around 17.5–17.7
seconds it opens the OS cryptex in Preboot and attempts the APFS graft/root-hash
authentication. The visible output ends this operation with
`Authentication error (80)`. PID 1 then enters orderly shutdown: it kills
processes, unmounts Preboot and System, and reaches `MACH Reboot` around 20
seconds. The video does not show a kernel-panic backtrace, a WindowServer
start, or a Navi 21 graphics test. The repeated ACPI `_PRW` messages occur
earlier; `igc: disable()` appears during shutdown. Neither establishes the
reboot cause.

## CryptexFixup gap in the generated Z790 EFI

The published Z790 first-boot config contains no `CryptexFixup.kext` entry,
and `make_gg_candidate.py` retains only six kexts. Its boot arguments also
omit `-crypt_force_avx`. The Z790 board-reference target does not run HAO's
`opencore-generic` pack, which adds both to the generic image. In the HAO
generic/X299 build, CryptexFixup 1.0.5 from the pinned OCLP source is loaded
immediately after Lilu; HAO's generic documentation records an OS cryptex
graft failure with error 80 without it. The i5-14600K supports AVX2, for
which `-crypt_force_avx` is needed to activate this fixup. This is a strong,
specific candidate explanation for the Z790 failure, but the corrected EFI
has not yet been boot-tested on the Z790.

**Current stop:** Do not write another image, alter the GPU stack or remove
`-radvesa`. First prepare an EFI-only, reversible CryptexFixup test from the
pinned OCLP payload, retaining the original ADATA config and Tahoe fallback.
Verify both kext file hashes against HAO's `kext-provenance.json`, add the
OpenCore kext entry immediately after Lilu, append `-crypt_force_avx`, and
validate the result with OpenCore 1.0.5 `ocvalidate` before a single boot.
Also record the actual edited ADATA config (`boot-args`, `csr-active-config`,
`SecureBootModel`) and the OS cryptex seal/root-hash records. If the EFI-only
test still fails, these records remain necessary for diagnosis.
The [exact EFI-only procedure](CRYPTEX-EFI-TRIAL.md) uses the now reported
verbose config hash and stages the change without modifying the image.

## Completed verbose diagnostic procedure

1. Recover access to the existing Tahoe/OpenCore fallback through a known
   firmware boot path. The missing firmware entry after NVRAM reset does not
   by itself show that the Samsung EFI or its data was erased. Do not edit
   that EFI, erase any disk or reset NVRAM again for this test. If the
   fallback cannot be selected, stop and report the firmware boot options.
2. On Tahoe, identify the ADATA SU630 by model, internal SATA bus and
   capacity before mounting **its** EFI. Preserve a byte-for-byte copy of
   `EFI/OC/config.plist` outside the EFI. Confirm whether the tested config
   was the generated `final-3` config (reported SHA-256
   `353e837a3ca0ba032cdb875c0deec570688a3369186634abc69aa77f8675ac62`)
   or a later edit.
3. In the **ADATA** `config.plist` only, append `-v` to
   `NVRAM/Add/7C436110-AB2A-4BBB-A880-FE41995C9F82/boot-args`. Keep
   `-radvesa` and every other boot argument and EFI setting unchanged.
   Check the edited file with `plutil -lint` and the matching OpenCore
   `1.0.5` `ocvalidate`. Record its new SHA-256. Do not modify the Samsung
   EFI or use an unvalidated config.
4. Make **one** ADATA boot attempt through F8. Record a phone video from
   the OpenCore picker through the black screen/reboot and photograph the
   final visible verbose lines. Report the chosen EFI/config hash, last
   visible lines and time to reboot. Then use the existing Tahoe fallback.

The video identifies the OS cryptex authentication failure before the graphics
stack could be evaluated. The missing Navi 21 userspace stack remains a
separate, unfinished installation stage.
