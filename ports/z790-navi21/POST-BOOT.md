# Z790 / Navi 21: first Golden Gate desktop and next checks

Dogansan reports reaching a macOS 27 desktop from the `26B131` image on the
dedicated ADATA SU630 after disconnecting three non-APFS SATA drives and
temporarily hiding three mixed-format NVMe controllers. The RX 6800 XT drives
his Samsung Odyssey G85SB at 3440 × 1440 over DisplayPort; Ethernet and
System Settings work. System Profiler reports Metal 3 and the Navi 21
accelerator appears in IORegistry, while shader compilation and GPU readback
are still untested. Finder and Dock icons, glass
rendering and Control Center did not yet work correctly at first desktop. This is a reported
physical boot, **not** a qualified Metal shader/readback, RenderBox or filesystem result. A
screenshot is not required for the next diagnostic step.

**December 19 follow-up:** after restoring the ADATA `config.plist` to SHA-256
`2f36308a56eaf120af626108c83383ff8681e7891b35eda0e1727ff84ed705f5`,
dogansan reports a clean desktop boot with all three NVMe drives active.
The live report again shows Golden Gate `26B131`, the Navi 21 accelerator,
Metal 3 enumeration, loaded X6000 kexts and working DisplayPort output.
Finder opens a window but folder selection does not navigate; Finder and
Dock icons are blank or placeholders. Control Center and Liquid Glass still
do not render correctly. The HAO interface directory is absent. This is a
successful **post-setup** boot with those NVMe drives present; it does not
show that Language Chooser setup would have completed with them present.
Keep the Finder navigation failure distinct from the icon drawing failure
when testing the desktop profile. Shader compilation and GPU readback remain
unverified on this Z790.

The installed ADATA image and EFI are now a valuable working baseline. Keep
them unchanged while collecting the first report. Do not copy X299 Radeon VII
system binaries or its machine-bound snapshot scripts into this Z790 install.

## December 19: physical post-boot trials reported by dogansan

These are reports from his ADATA SU630, not changes to the public first-boot
image. Keep the original XID `474` as a fallback and record each newer
snapshot separately.

| Trial | Active snapshot / result | Still open |
| --- | --- | --- |
| Desktop profile (`finder`, `dock`, `option`, `foundation`) | XID `7214`; Finder now navigates folders and opens apps | Finder and Dock icons remain white boxes |
| Control Center interface set | XID `8304`; all 1,895 interface files matched the published SHA-256 manifest; panel opens and shows disabled Wi-Fi/Bluetooth controls | Menu bar Wi-Fi/Bluetooth symbols remain blank |
| FAT and exFAT data-volume trials | An `msdos` EFI volume auto-mounted after reboot; one exFAT test volume passed read/write, readback and eject | FAT16 versus FAT32 and exFAT auto-mount need separately identified test volumes; NTFS and extFS untested |
| RX 6800 XT RenderBox capability probe | `framebufferRead=no`, explicit-copy `0/256` mismatches, native-framebuffer `256/256` mismatches | No Navi 21 RenderBox adapter installed or qualified |

For the desktop trial, dogansan used an Apple-signed Tahoe **25G342**
`iconservicesagent` (SHA-256
`56f6dcb532ad166f918378b2acbb7c227dc86b666bab4ca0233d69ec7cca80dd`)
and locally adapted the X299 preparation tools. This differs from the X299
25G422 donor pin below; the two machine-specific input sets must not be
silently interchanged. The Control Center trial used the public
`hao-runtime-26B131-497f12609b76-fold-witness-public.tar.gz` archive
(SHA-256 `bbf6d6674ec20895a9fa7253973e9fd327b558d39ff16320f3b9a7f0fdd69070`)
and checked all 1,895 files against
`evidence/controlcenter-if-merged-26B131-sha256.json`. The FAT trial applied
`FSKit/msdosUseFSKitModule=false`, `DiskArbitration/FSKitModulesProbe=false`
and `DAMountMethod=kext` on Data with transaction receipts and a restore
path. It did not qualify Windows or Linux filesystem drivers.

The probe is a direct physical Navi 21 measurement: an explicit destination
copy works in this 256-pixel test while the native framebuffer read does not.
It justifies **testing** the X299 destination-copy mechanism on Navi 21; it
does not validate the full X299 RenderBox hook, shader specializations,
ASTC/Weather handling or global process activation.

**Do the remaining fix development and physical tests while booted into the
working Golden Gate installation on the ADATA.** The Tahoe host was used to
produce the initial image and donor inputs; it is a fallback if Golden Gate
cannot boot. Do not treat Tahoe as the implementation host for Finder, Dock,
Control Center, filesystem or Navi 21 RenderBox fixes. Build each candidate
in a separate work directory on Golden Gate, verify its file plan, and select
a new recoverable ADATA System snapshot for the trial. Preserve the current
working snapshot and EFI; do not overwrite the live sealed System files in
place. If a candidate cannot be built or activated on Golden Gate, record the
specific blocker before considering a Tahoe-based recovery step.

Dogansan can use Codex or Claude **on Golden Gate** with the public HAO-X299
and HAO-Graphics-Stacks repositories. Give the assistant this report and the
exact Z790 build/EFI records; ask it to adapt one fix at a time, show the file
plan and rollback, and verify the result before a physical trial. The X299
scripts are reference implementations, not commands to run unchanged on the
ADATA. Ask the assistant to document each Z790 adaptation clearly: source
commit and input hashes, changed files and why, exact build and test commands,
observed result and rollback path. Publish reproducible source and sanitized
evidence without private EFI credentials or Apple binaries.

## 1. Capture the live baseline without modifying the system

Run this in Terminal while booted from the ADATA. It writes one text file to
the current account's Desktop and changes no EFI, driver or System file.
Send the file privately; `system_profiler` may include display details.

```sh
report="$HOME/Desktop/z790-26B131-first-desktop.txt"
{
  date
  sw_vers
  uptime
  nvram boot-args
  system_profiler SPDisplaysDataType
  ioreg -w0 -l -rc IOAccelerator | grep -E '"(IOClass|MetalPluginName|IOGLBundleName)"' || true
  kextstat | grep -E 'AMDRadeonX6000|AMDSupport|WhateverGreen|AppleIGC' || true
  for file in /usr/lib/hao/libhao.dylib /usr/lib/hao/libhao_identity.dylib \
    /System/Library/PrivateFrameworks/GPUCompiler.framework/Versions/32023/Libraries/libGPUCompilerImplLazy.dylib; do
    if test -f "$file"; then shasum -a 256 "$file"; else printf 'MISSING %s\n' "$file"; fi
  done
  if test -d /usr/lib/hao/if; then
    printf 'HAO interface files: '
    find /usr/lib/hao/if -type f | wc -l
  else
    echo 'HAO interface directory: absent'
  fi
  ps -axo pid,comm | grep -E '[D]ock|[F]inder|[C]ontrolCenter|[i]conservicesagent|[W]indowServer' || true
} > "$report" 2>&1
printf 'Saved %s\n' "$report"
```

Also report in words whether Finder opens, whether icons are blank or absent,
whether the Dock itself appears, and whether clicking Control Center opens
nothing or crashes. A phone photo is optional. `Metal: Supported` in System
Profiler and visible DisplayPort output do not by themselves prove shader
compilation and pixel readback.

## 2. Restore the desktop in separate reversible trials

The following is the original trial sequence. Dogansan has now booted its
Finder and Control Center snapshots; see the December 19 results above for
the remaining icon-rendering faults.

1. **Finder, Dock and basic application icons first.** Compare this Z790's 26B131
   SkyLight/Foundation UUIDs, HAO Runtime and IconServices agent against the
   [X299 desktop-profile source](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/desktop-profile).
   That source requires an exact Apple-signed Tahoe 25G422 IconServices donor.
   Build a Z790 candidate offline and validate its file plan and rollback
   before selecting a new ADATA System snapshot. A per-user icon-cache reset
   is useful only after fresh icon renders work; it cannot repair a broken
   renderer by itself. Record remaining dynamic-icon animation or drawing
   faults for the later RenderBox trial.
2. **Control Center and Wi-Fi/Bluetooth icons next.** The X299 panel required a matched set of
   [1,895 HAO interface/thunk files](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/controlcenter),
   not a standalone UI preference. The Z790 Runtime variant lacks these
   external units. Recreate them from the pinned public HAO asset, verify
   every hash and the two local SkyLight/Foundation records, then prepare a
   separate Z790 snapshot trial. Do not copy the files into a live sealed
   System volume. Check that the Wi-Fi and Bluetooth controls and their
   menu bar icons render correctly in the **disabled** state. This visual
   check is separate from connecting the BE200 or qualifying wireless
   networking. Record any icons that still render incorrectly for the
   later RenderBox trial.

If any trial stalls or raises a new question, stop and contact
KGP immediately. Share the exact output and current ADATA snapshot/EFI
state before changing more files.
The X299 source and physical reports are references, not verified Z790
installers.

Each trial needs a known-good ADATA boot/snapshot fallback and a separate
result.

## 3. Add other filesystems after the desktop is stable

Do not erase or reformat the temporarily disconnected NVMe drives. Reconnect
one at a time after a shutdown and a recorded rollback point. APFS/HFS+ are
the first baseline. Qualify FAT16 and FAT32 auto-mount, then exFAT, each with
a separately identified test volume and result. The [X299 filesystem record](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/DECEMBER-9-FILESYSTEMS.md)
describes the combined FSKit/DiskArbitration trial and a host-specific exFAT
`fstab` edit. Those exact scripts include X299 state and volume identities,
so they require adaptation and fresh checks on Z790. After the FAT family,
test Windows NTFS and Linux extFS separately. On X299 they used separately
licensed Paragon drivers and a matching AuxKC; those binaries and licenses
are not part of this repository. Do not treat their presence on a connected
drive as proof that Golden Gate can mount them. The reported `msdos` EFI
auto-mount and exFAT read/write trial are enough to continue with a separate
RenderBox snapshot; they do not finish FAT16, FAT32 or exFAT qualification.

## 4. Adapt RenderBox for Navi 21 in guarded trials

Treat the remaining Liquid Glass, widgets, dynamic application icons and
other RenderBox defects as one later, separately reversible workstream. KGP
and dogansan can develop the Navi 21 adaptation together because the result
also matters for the general RX 6800 graphics stack. First capture a physical
RX 6800 XT baseline and run the
[Navi 21 framebuffer-read probe](../../tools/navi21_renderbox_probe.m).
Then compare the observed behavior with the
[X299 Radeon VII RenderBox source](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/renderbox)
and adapt only the required branches. A passing explicit-copy path with a
failing native path is the gate for the destination-copy workaround. Do not
install Radeon VII binaries unchanged on Navi 21. Record widgets, dynamic
icons, menu bar graphics and System Settings separately before calling the
RX 6800 candidate qualified.

Dogansan's RX 6800 XT passed that probe gate. For the first candidate, use
the matching **26B131** RenderBox framework and shader resources from his
Golden Gate build, adapt the device guard to his exact Metal device name,
and inspect the shader-specialization names, texture bindings and fallback
behavior before installation. The public X299 `prepare.py` is tied to a
pinned cache UUID and hashes; it will not by itself build a Z790 candidate.
The X299 `StatusRenderBoxFix-SettingsSkip-20261216.m` also contains
Radeon VII name checks and host-specific process exclusions. It is source
for review, not a file to deploy unchanged.

Start with `iconservicesagent` only on a separate ADATA snapshot. Verify that
the adapter loads in that process, count successful destination-copy draws,
and compare fresh Finder/Dock icons with the pretrial state. Only after a
passing narrow trial should Control Center and MenuBarAgent be tested, then
Dock/widgets. Keep System Settings outside the first global activation test:
the X299 Settings-specific exclusion was a later responsiveness fix, not an
established Z790 result. Preserve XID `8304` and its rollback throughout.
Record the exact local source diff, framework/helper hashes, validation,
snapshot ID and observed output before publishing a Navi 21 candidate.
The [source-candidate and physical-trial guide](RENDERBOX-TRIAL.md) now gives
the exact build, dry-run and snapshot-trial commands for dogansan's
RX 6800 XT. Its broad status profile includes the Settings and WindowServer
exclusions and keeps XID `8304` as fallback; it remains unqualified until
the physical results are reported.

If fresh icon renders become correct but older icons stay white, adapt the
[X299 per-user icon-cache recovery](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/icon-cache)
to the Z790 helper identity and backup location. That tool first preserves
the existing IconServices and Dock icon caches, then restarts those services
and verifies that Dock pins survive. Its unmodified script checks for the
X299 `rbfix.dylib` and stores backups under an X299-named path, so it is not
a ready Z790 command. Do not reset the whole Dock or discard its preferences
merely to remove cached placeholders. If fresh icons are still white, fix
the RenderBox path before rebuilding either cache.
