# Z790 cryptex EFI-only test after `final-3`

The first physical ADATA boot reached `launchd`, then stopped with OS cryptex
`Authentication error (80)` and rebooted. The `final-3` Z790 EFI omitted
`CryptexFixup.kext` and `-crypt_force_avx`. HAO's generic and the X299 path use
both for the rebuilt OS cryptex. This is a plausible cause, not a proven Z790
fix. No new 100 GiB image or whole-disk write is needed for this test.

The original [six-kext first-boot config](firstboot-config-final3-historical.plist) and its hash
remain published as the historical `final-3` input. The [canonical corrected sanitized
config](firstboot-config.plist) shows the CryptexFixup entry, `-crypt_force_avx`
and the first-boot diagnostic flag `-v` publicly.
It has dummy SMBIOS values and is **not** a substitute for dogansan's private,
image-bound EFI. The local script below derives the same change from his
actual installed config and extracts the exact CryptexFixup 1.0.5 files from
HAO's already pinned OCLP source. It checks both file hashes against HAO's
`kext-provenance.json` and requires OpenCore 1.0.5 `ocvalidate`.

## Stage and validate on the booting Tahoe system

1. Pull this repository. Identify the **ADATA SU630** afresh by SATA model,
   240,057,409,536-byte size and previously recorded serial hash. Its disk
   number can change. Mount **its** EFI partition and record its actual mount
   path. Do not mount or edit the Samsung fallback EFI. Keep the existing
   original ADATA `config.plist` backup.
2. Set `Z790_ADATA_EFI` to that verified EFI partition's mount path. The path
   must contain `EFI/OC/config.plist`. The following only stages files under
   the private Tahoe work directory; it does not change the mounted EFI:

   ```sh
   Z790_GFX="$HOME/z790-hao-work/HAO-Graphics-Stacks"
   Z790_HAO="$HOME/z790-hao-work/hao-patcher"
   Z790_ADATA_EFI="/Volumes/REPLACE-WITH-VERIFIED-ADATA-EFI-MOUNT"
   Z790_TRIAL="$HOME/z790-hao-work/cryptex-efi-trial-1"
   test -f "$Z790_ADATA_EFI/EFI/OC/config.plist" || exit 1
   test ! -e "$Z790_TRIAL" || exit 1
   mkdir -m 700 "$Z790_TRIAL"
   unzip -p "$Z790_HAO/store/inputs/opencore-release-1.0.5/OpenCore-1.0.5-RELEASE.zip" \
     Utilities/ocvalidate/ocvalidate > "$Z790_TRIAL/ocvalidate"
   chmod 700 "$Z790_TRIAL/ocvalidate"
   shasum -a 256 "$Z790_ADATA_EFI/EFI/OC/config.plist"
   ```

3. Use the full hash printed by `shasum` in this next command. The script
   accepts only the reported original `final-3` hash or the subsequently
   reported verbose hash (`56ac8521a4954400c07f2cdf13b87819c4b46875c4b9d4ba51bb39acdee6e97a`).
   It refuses a changed source, an already-added CryptexFixup entry, missing
   image-bound `HaoExec`, missing `-radvesa`, an unpinned OCLP archive, wrong
   SIP/Secure Boot values, wrong kext file hashes or a validator other than
   OpenCore 1.0.5:

   ```sh
   python3 "$Z790_GFX/ports/z790-navi21/firstboot/prepare_cryptex_efi.py" \
     --hao "$Z790_HAO" \
     --config "$Z790_ADATA_EFI/EFI/OC/config.plist" \
     --expect-config-sha256 56ac8521a4954400c07f2cdf13b87819c4b46875c4b9d4ba51bb39acdee6e97a \
     --ocvalidate "$Z790_TRIAL/ocvalidate" \
     --output "$Z790_TRIAL/staged"
   ```

   The result contains only `config.plist`, `CryptexFixup.kext` and
   `record.json`. **Do not upload this folder:** its config retains private
   SMBIOS values. Share only the `record.json` hashes and boot result; review
   its boot arguments before sharing.

## Apply the two-file change to the ADATA EFI

Proceed only after the stage succeeds and the ADATA identity and EFI mount
are still correct. Preserve the current ADATA config outside that EFI, then
copy **only** the staged kext and config to that EFI:

```sh
test ! -e "$Z790_ADATA_EFI/EFI/OC/Kexts/CryptexFixup.kext" || exit 1
cp -p "$Z790_ADATA_EFI/EFI/OC/config.plist" "$Z790_TRIAL/config.before-cryptex.plist"
ditto --norsrc --noextattr --noacl \
  "$Z790_TRIAL/staged/CryptexFixup.kext" \
  "$Z790_ADATA_EFI/EFI/OC/Kexts/CryptexFixup.kext"
cp "$Z790_TRIAL/staged/config.plist" "$Z790_ADATA_EFI/EFI/OC/config.plist"
shasum -a 256 "$Z790_TRIAL/staged/config.plist" \
  "$Z790_ADATA_EFI/EFI/OC/config.plist"
"$Z790_TRIAL/ocvalidate" "$Z790_ADATA_EFI/EFI/OC/config.plist"
shasum -a 256 \
  "$Z790_ADATA_EFI/EFI/OC/Kexts/CryptexFixup.kext/Contents/Info.plist" \
  "$Z790_ADATA_EFI/EFI/OC/Kexts/CryptexFixup.kext/Contents/MacOS/CryptexFixup"
```

Confirm the two config hashes match, `ocvalidate` reports no issues, and the
ADATA kext's two file hashes match `record.json` (`e386c05d...` and
`7d746c6a...`). Keep `-v` if it was present,
and keep `-radvesa`; this test does not introduce Navi 21 acceleration. Make
one F8 boot from ADATA, record the last visible lines or desktop result, then
return to Tahoe. If it still stops at the cryptex graft, preserve the original
config and collect the cryptex seal/root-hash records for the next diagnosis.

The staged files and the backup under `Z790_TRIAL` stay on Tahoe and make the
EFI change reversible. The Samsung EFI and ADATA system volume are untouched.
