# Z790 Language Chooser: EFI-only trial after the Navi 21 DisplayPort boot

The December 19 Navi 21 boot reached `SetupAssistantSpringboard` and showed
Apple's progress bar. On X299, `-v` also gave way to the userspace `Installer
Progress` bar. Clearing `prev-lang:kbd` let the Language Chooser appear. On
Z790, the first visible chooser attempt then stopped at `Waiting for buddy to
launch...` after English was selected. The SATA HDDs and one SATA SSD were
disconnected, but mixed M.2 drives remained. The supplied logs do not prove a
blocked mount or identify a filesystem as the cause. On X299, a later setup
wait ended when other physical drives were isolated.

This procedure changes **one key in the ADATA EFI config** and then tests the
ADATA with Windows/Linux and FAT/exFAT data drives disconnected or disabled. It leaves the
100 GiB image, APFS volumes, and Samsung EFI unchanged. The ADATA's own EFI
partition uses FAT and must remain connected.

Dogansan has already applied this EFI edit and validated the installed config
at SHA-256 `2f36308a56eaf120af626108c83383ff8681e7891b35eda0e1727ff84ed705f5`.
For his next boot, keep that EFI unchanged and proceed directly to the
physical isolation test below. The staging commands remain for someone who
has not applied the edit yet.

## Stage and validate on dogansan's Tahoe system

1. Shut down any other EFI editing tool. Use `diskutil list physical`,
   `diskutil info` and `system_profiler SPSerialATADataType` to identify the
   **internal SATA ADATA SU630, 240,057,409,536 bytes**, and its EFI slice.
   Do not assume a fixed `diskN`. Mount only that slice. In the commands
   below, set `ADATA_DISK` to the verified whole-disk identifier.

```sh
ADATA_DISK=diskN
diskutil info "$ADATA_DISK"
system_profiler SPSerialATADataType | grep -A 15 -B 4 'ADATA SU630'
diskutil mount "${ADATA_DISK}s1"
EFI_MOUNT=$(/usr/bin/python3 -c 'import plistlib,subprocess,sys; p=plistlib.loads(subprocess.check_output(["diskutil","info","-plist",sys.argv[1]])); print(p["MountPoint"])' "${ADATA_DISK}s1")
printf 'ADATA EFI mount: %s\n' "$EFI_MOUNT"
test -f "$EFI_MOUNT/EFI/OC/config.plist" || exit 1
```

2. Read the current hash. It should differ from the original image hash,
   because `agdpmod=pikera` was added after the transfer. Preserve its exact
   value for the report. Stage the language edit privately. The script
   refuses an EFI without the checked CryptexFixup, `-v` and `agdpmod=pikera`
   combination, or if `prev-lang:kbd` is already set or cleared.

```sh
GRAPHICS="$HOME/z790-hao-work/HAO-Graphics-Stacks"
OC_ARCHIVE="$HOME/z790-hao-work/downloads/OpenCore-1.0.5-RELEASE.zip"
VALIDATOR="$HOME/z790-hao-work/ocvalidate-1.0.5"
TRIAL="$HOME/z790-hao-work/language-efi-trial-1"
echo '2608743afe81001114a85b6fba6555edbc43813b82538e1f70220aeb0662d8be  '"$OC_ARCHIVE" | shasum -a 256 -c -
unzip -p "$OC_ARCHIVE" Utilities/ocvalidate/ocvalidate > "$VALIDATOR"
chmod 700 "$VALIDATOR"
echo 'cf4e2fa53fee10f57a5bf8437b9b1f88ef0eb11f7604a44f54307ef6e8fe1d1b  '"$VALIDATOR" | shasum -a 256 -c -
CURRENT_SHA=$(shasum -a 256 "$EFI_MOUNT/EFI/OC/config.plist" | awk '{print $1}')
printf 'Current ADATA config SHA-256: %s\n' "$CURRENT_SHA"
python3.14 -I "$GRAPHICS/ports/z790-navi21/firstboot/stage_language_efi.py" \
  --efi-root "$EFI_MOUNT" --out "$TRIAL" \
  --expected-sha256 "$CURRENT_SHA" --ocvalidate "$VALIDATOR"
plutil -lint "$TRIAL/config.plist"
```

3. Keep a private backup, copy **only** the staged config to the confirmed
   ADATA EFI, and read it back. Stop if any command fails; restore the backup
   before another boot. The staged record contains the expected new hash.

```sh
cp -p "$EFI_MOUNT/EFI/OC/config.plist" "$TRIAL/config-before.plist"
cp "$TRIAL/config.plist" "$EFI_MOUNT/EFI/OC/config.plist"
sync
cmp "$TRIAL/config.plist" "$EFI_MOUNT/EFI/OC/config.plist"
plutil -lint "$EFI_MOUNT/EFI/OC/config.plist"
"$VALIDATOR" "$EFI_MOUNT/EFI/OC/config.plist"
shasum -a 256 "$EFI_MOUNT/EFI/OC/config.plist"
diskutil unmount "${ADATA_DISK}s1"
```

If the final checks fail, mount the same ADATA EFI again and restore
`"$TRIAL/config-before.plist"` to `EFI/OC/config.plist`. Do not edit the
Samsung EFI or reset NVRAM.

## One physical boot

Shut down. Disconnect or firmware-disable drives with Windows, Linux,
FAT16, FAT32 or exFAT data partitions and external media of those types. For
the follow-up after the spinner stalled, this also includes the mixed internal
M.2 drives; disconnecting only SATA HDDs and the other SATA SSD was
insufficient. Power down before removing an M.2 drive. Do not remove the ADATA
or its FAT EFI partition.
Drives containing only APFS or HFS+ data volumes may stay connected. Leave
the ADATA and the same RX 6800 XT DisplayPort cable connected.
Select the ADATA once through the ASUS F8 picker. Wait up to ten minutes for
Language Chooser, Setup Assistant or Finder. If Language Chooser appears,
choose English and proceed with FileVault off for the first test. Record a
photo of the final visible screen and whether the system remains running.

Reconnect the other drives before returning to Tahoe. If setup is still
blocked, preserve this boot's `launchd.log`, `displaypolicyd.log`, new
DiagnosticReports, and a read-only record of the ADATA EFI hash. Report both
the original and new config hashes and the `ocvalidate` output. This one
boot combines the two X299-derived conditions to reach a usable setup; it
does not identify which condition mattered unless tested separately later.
