# ADATA physical boot reports

**Later result:** the issues described in the first desktop report below
were addressed in subsequent physical snapshots. Dogansan reports working
Finder and Dock icons, Control Center, menu bar status icons and smooth Liquid
Glass with the two-stage Navi 21 RenderBox profile. See the
[December 19 post-boot result](../POST-BOOT.md#4-navi-21-renderbox-physical-result).
Metal shader/readback and long-uptime stability remain unqualified.

## Navi 21 image physical boots: December 19

**First desktop reached.** Dogansan reports booting the ADATA into macOS
27.2.1 (`26B131`) after disconnecting three non-APFS SATA drives and
temporarily hiding three mixed-format NVMe controllers in OpenCore
DeviceProperties (`class-code = <FF000000>`, `IOName = #display`). His Samsung
Odyssey G85SB was online at 3440 × 1440 over DisplayPort; AppleIGC Ethernet
was `en0`, and System Settings, Spotlight and Terminal worked. He reports
approximately one hour of uptime with no crash. His redacted read-only report
shows Metal 3 in System Profiler, the X6000 driver kexts loaded,
`AMDRadeonX6000_AMDNavi21Hardware` and
`AMDRadeonX6000_AMDGFX10GraphicsAccelerator` in IORegistry, plus an
`AppleDisplay` and `IOAccelCommandQueue`. This establishes a physically
initialized GPU and display. No Metal shader or render/compute readback has
yet been reported, so the accelerated rendering path remains unqualified.
At this point in the chronology, Finder/Dock icons, glass rendering and Control Center remained broken. The
[post-boot plan](../POST-BOOT.md) starts with a read-only live report, then
separates desktop, Control Center, RenderBox and filesystem work. The previous
Language Chooser and storage-isolation results below remain historical.

**Language Chooser reached; setup still waiting after selection.** Dogansan
reports that adding `prev-lang:kbd` to the ADATA EFI's `NVRAM/Delete` made the
Language Chooser visible immediately. The installed config SHA-256 was
`2f36308a56eaf120af626108c83383ff8681e7891b35eda0e1727ff84ed705f5`;
OpenCore 1.0.5 `ocvalidate` reported no issues. DisplayPort on the RX 6800 XT
remained visible. With two SATA HDDs and another SATA SSD disconnected, he
selected English, but the spinner remained for more than ten minutes. His
internal M.2 drives with Windows/Linux data partitions were still attached.

The supplied `install.log` records `Language Chooser[362]: continue pressed`
at 02:57:52, followed by state 9 and `Waiting for buddy to launch...`. It does
not record a completed handoff to Setup Assistant. The supplied `launchd.log`
starts at 03:11:18, the **next boot**, and ends before language selection on
that attempt; its `msdos` and `exfat` service starts do not establish which
filesystem, if any, blocked the first attempt. No graphics failure is reported
at the chooser, but accelerated rendering has not yet been qualified.

The next controlled boot needs only the ADATA plus any drives carrying APFS or
HFS+ data volumes exclusively. Temporarily remove or disable the remaining
mixed M.2 drives with Windows/Linux data partitions, then retry language
selection with the same ADATA EFI and DisplayPort connection. Every bootable
disk in this test has an EFI partition; ADATA's is FAT and must remain. The
isolation concerns the **other drives and their data partitions**, not removal
of ADATA's EFI. This is a diagnostic test based on the earlier X299 setup wait, not proof
that a particular Z790 volume caused this wait. It does not rebuild or rewrite
the image. Reconnect the other drives after the test before returning to Tahoe.

Dogansan reports that the guarded 100 GiB `navi21-2` image transfer to his
dedicated ADATA SU630 completed with image SHA-256
`3824344b52dcfd872b1212c42a98e8106a79164aad6c866b6bddfb4c5a60f492`.
The readback, APFS growth to 239,847,653,376 bytes, `fsck_apfs` exit 0, and
comparison of 430 substantive installed EFI files passed. The original image
config SHA-256 was
`8db66b1527aa882b845318a89b3a20d83327e9ff1c8df07c54270d1626011e37`.

On the first physical boot, the DisplayPort monitor went black at the graphics
handoff. His read-only ADATA logs showed `WindowServer`, `loginwindow`,
`MenuBarAgent`, and Ethernet running for more than three minutes before he
manually rebooted to Tahoe. He reported no WindowServer crash report or kernel
panic from this attempt. That distinguishes it from the historical `final-3`
CoreDisplay abort below.

He backed up the ADATA config and added only `agdpmod=pikera` to its boot
arguments, then validated with OpenCore `ocvalidate`. On the next boot, the
DisplayPort monitor showed the Apple logo and a progress bar instead of a
black screen. In the supplied read-only `displaypolicyd.3:0:0.log`, the link
trained with four HBR3 lanes; EDID `4c2d:72f2`, `FB[0] - ON`, and an online
framebuffer appeared at 01:32:15. The same log ends with
`ERROR: FEC is NOT running`. That line is a clue about the DisplayPort link,
not proof that the screen froze because of FEC. The supplied `launchd.log`
shows `WindowServer` running and `SetupAssistantSpringboard` starting at
01:32:24, but the Apple progress bar stayed near its midpoint. Those process
starts do not prove that the setup UI rendered or that Metal shader
compilation succeeded. The edited config hash has not yet been reported. No
Finder or accelerated readback has been observed.

**Historical one-boot test, now completed:** first make the checked, config-only
[Language Chooser EFI edit](LANGUAGE-CHOOSER-EFI-TRIAL.md), retaining
`agdpmod=pikera` and the same DisplayPort connection. Then shut down and
temporarily disconnect or firmware-disable drives with Windows, Linux,
FAT16, FAT32 or exFAT data partitions, and any external media of those types.
Drives containing only APFS or HFS+ data volumes may stay connected. EFI
partitions are necessarily FAT; leave the ADATA's EFI connected. Start it once through
the ASUS F8 picker and allow up to ten minutes for the Language Chooser, Setup
Assistant or Finder. Record what appears and whether the system remains
running. Restore the other drives before returning to Tahoe. This tests the
language entry and avoids the later X299-style storage wait in one physical
attempt. It needs no image rebuild or disk write.

The X299 hardware sequence reached the same `Installer Progress` userspace
bar with `-v` already set. Its Language Chooser became visible after clearing
`prev-lang:kbd` through OpenCore `NVRAM/Delete`. Only after language selection
did a later Setup Assistant wait involve a different drive's exFAT partition;
setup completed after other drives were isolated. The Z790 `launchd.log` starts
`com.apple.fskit.exfat` at
01:32:15 and `SetupAssistantSpringboard` at 01:32:24. This timing does not
identify a blocked mount. The supplied logs also contain no Language Chooser
launch. The published Z790 first-boot template removes `prev-lang:kbd` from
`NVRAM/Add` but did not clear a retained firmware value. The current template
now places the key in `NVRAM/Delete`; the already installed ADATA EFI needs the
linked config-only edit. If the isolated ADATA still stops at the bar,
return to Tahoe and preserve that boot's logs and new DiagnosticReports.
HDMI is a later comparison if the display link remains suspect.

This section records a tester report and selected local log lines. It does not
publish the complete logs because they may contain machine or network data.

**December 18 update:** Dogansan reports that the checked CryptexFixup EFI
change cleared OS cryptex authentication error 80. The next boot reached
multi-user `launchd`, then WindowServer aborted repeatedly while creating a
display. The [sanitized six-report signature](windowserver-display-failure-20261218.json)
and the matching 26B131 CoreDisplay binary identify its assertion as
`Failed to create MetalDevice (%s)` in `Display.cpp:3228`. This identifies
the immediate display initialization failure, not which missing driver or
shim caused it. No Finder or Navi 21 acceleration has been observed.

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

## Historical CryptexFixup gap in the generated `final-3` EFI

The historical `final-3` config contained no `CryptexFixup.kext` entry,
and the original `make_gg_candidate.py` retained only six kexts. Its boot
arguments also omitted `-crypt_force_avx`. The Z790 board-reference target does not run HAO's
`opencore-generic` pack, which adds both to the generic image. In the HAO
generic/X299 build, CryptexFixup 1.0.5 from the pinned OCLP source is loaded
immediately after Lilu; HAO's generic documentation records an OS cryptex
graft failure with error 80 without it. The i5-14600K supports AVX2, for
which `-crypt_force_avx` is needed to activate this fixup. The EFI-only
test has now confirmed that this correction clears the observed cryptex
error. The [canonical new-build EFI](README.md#reproduce-the-offline-first-boot-check)
includes CryptexFixup, `-crypt_force_avx` and diagnostic `-v` from the start.

**Current stop:** The six `WindowServer-*.ips` files have an identical
`SIGABRT` stack in `CoreDisplay_CreateDisplayForCGXDisplayDevice`. The exact
CoreDisplay binary UUID matches the retained X299 copy; its disassembly
shows an assertion after Metal device creation fails. `dss_shim.dylib` and
`windowserver_filter.dylib` were loaded, but the reports do not isolate their
effect or prove AMD driver attachment. The EFI still uses `-radvesa`, which
disables AMD acceleration, and the original image has no installed Navi 21
userspace recipe. Before another write or boot, follow the
[corrected offline image path](../BUILD-CORRECTION-20261218.md).
The scratch overlay and read-only installed-file audit remain useful inputs,
but no live Golden Gate patch or additional boot of this image is requested.
Keep the current EFI and Tahoe fallback.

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

This earlier video identified the OS cryptex authentication failure before
the graphics stack could be evaluated. The subsequent corrected boot reached
WindowServer and exposed the separate display/Metal-device failure above.
