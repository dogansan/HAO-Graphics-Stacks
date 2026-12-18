# First physical ADATA boot: tester-reported failure

Dogansan reports four attempts to start the dedicated ADATA SU630 UEFI
entry through the firmware's F8 one-time boot picker. Each showed an Apple
logo, then a black screen after about five seconds, followed by a reboot
roughly 10–20 seconds later. The attempted EFI did **not** show verbose
output. A reset of NVRAM before the fourth attempt did not change the result
and removed the Samsung OpenCore entry from the firmware's F8 list.

These are physical tester observations, not a panic log or a proved graphics
failure. The published first-boot config contains `-radvesa` but not `-v`;
we do not yet know whether the exact byte-verified ADATA EFI or an edited
copy was used for these attempts. No booted Golden Gate desktop or Navi 21
acceleration has been reported.

## One next diagnostic boot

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

If the display goes black before readable verbose text appears, report that
exact point. The missing Navi 21 userspace stack could be related to a
graphics transition, but the black screen followed by a reboot also admits
other early boot failures; the current evidence does not distinguish them.
Do not rebuild or rewrite the 100 GiB image until this boot evidence is
reviewed.
