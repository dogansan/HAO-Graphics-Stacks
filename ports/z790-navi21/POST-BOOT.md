# Z790 / Navi 21: physical post-boot results and remaining checks

**Current reported result (December 19):** on the ADATA SU630, XID `20575`
boots Golden Gate `26B131` with the broader RX 6800 XT RenderBox profile,
a later OpenCL overlay and an MPSGraph heap adapter.
Finder, Dock and application icons work after the earlier IconServices trial
and per-user cache recovery. Control Center, network/Wi-Fi menu bar graphics
and dropdown, the live Dock Calendar icon and Liquid Glass work in the
reported physical test. The [snapshot IDs, installed hashes and exact scope](../../evidence/navi21-z790-renderbox-physical-20261219.json)
are published. The tester also reports successful Metal, OpenCL, OpenGL and
VideoToolbox probes and mounted NTFS/extFS volumes. See the
[later qualification report](../../evidence/navi21-z790-qualification-20261219.md)
for test scope and reproducibility limits. The tester subsequently reported
Finder/Dock flicker during some operations which persists until reboot. Full
widget and long-uptime testing remain open; no permanent flicker fix is known.

## Earlier first-desktop baseline

Dogansan reports reaching a macOS 27 desktop from the `26B131` image on the
dedicated ADATA SU630 after disconnecting three non-APFS SATA drives and
temporarily hiding three mixed-format NVMe controllers. The RX 6800 XT drives
his Samsung Odyssey G85SB at 3440 × 1440 over DisplayPort; Ethernet and
System Settings work. System Profiler reports Metal 3 and the Navi 21
accelerator appears in IORegistry, while shader compilation and GPU readback
were still untested **at that first desktop**. Finder and Dock icons, glass
rendering and Control Center did not yet work correctly at first desktop. This is a reported
physical boot, **not** a qualified Metal shader/readback, RenderBox or filesystem result. A
screenshot is not required for the next diagnostic step.

**December 19 follow-up:** after restoring the ADATA `config.plist` to SHA-256
`2f36308a56eaf120af626108c83383ff8681e7891b35eda0e1727ff84ed705f5`,
dogansan reports a clean desktop boot with all three NVMe drives active.
The live report again shows Golden Gate `26B131`, the Navi 21 accelerator,
Metal 3 enumeration, loaded X6000 kexts and working DisplayPort output.
At that earlier snapshot, Finder opened a window but folder selection did
not navigate; Finder and Dock icons were blank or placeholders. Control
Center and Liquid Glass did not render correctly. The HAO interface
directory was absent. This is a
successful **post-setup** boot with those NVMe drives present; it does not
show that Language Chooser setup would have completed with them present.
Keep the Finder navigation failure distinct from the icon drawing failure
when testing the desktop profile. Later snapshots supplied separate GPU
probe results; see the current qualification report above.

The installed ADATA image and EFI are now a valuable working baseline. Keep
them unchanged while collecting the first report. Do not copy X299 Radeon VII
system binaries or its machine-bound snapshot scripts into this Z790 install.

## December 19: physical post-boot trials reported by dogansan

These are reports from his ADATA SU630, not changes to the public first-boot
image. XIDs `474`, `7214`, `8304` and `10314` were preserved when XID
`11402` was selected.

| Trial | Active snapshot / result | Still open |
| --- | --- | --- |
| Desktop profile (`finder`, `dock`, `option`, `foundation`) | XID `7214`; Finder navigates folders and opens apps | Icons were white at this stage; recovered at XID `10314` |
| Control Center interface set | XID `8304`; all 1,895 interface files matched the published SHA-256 manifest; panel opens and shows disabled Wi-Fi/Bluetooth controls | Menu bar symbols were blank at this stage; network/Wi-Fi graphics recovered at XID `11402` |
| FAT and exFAT data-volume trials | An `msdos` EFI volume auto-mounted after reboot; one exFAT test volume passed read/write, readback and eject | FAT16 versus FAT32 and exFAT auto-mount need separately identified test volumes; later NTFS/extFS mounts are recorded separately |
| RX 6800 XT RenderBox capability probe | `framebufferRead=no`, explicit-copy `0/256` mismatches, native-framebuffer `256/256` mismatches | This was the gate for the later adapter trials |
| IconServices RenderBox and cache recovery | XID `10314`; helper mapped in `iconservicesagent`; `rebuild.py --apply` restored Finder, Dock and application icons | Broader status/widget hosts were tested next |
| Broader RX 6800 XT RenderBox profile | XID `11402`; helper mapped in `MenuBarAgent`, `Dock`, `ControlCenter` and `iconservicesagent`; network/Wi-Fi menu bar graphics, live Calendar tile and Liquid Glass work in the reported test | Full widget and long-uptime qualification remain open |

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

## 4. Navi 21 RenderBox physical result

The physical [framebuffer-read probe](../../tools/navi21_renderbox_probe.m)
showed that the RX 6800 XT needs an explicit destination-copy route for the
tested pixels. The Radeon VII binary was not copied into the Z790 system:
the [Z790 source staging tool](../../tools/stage_navi21_renderbox.py) builds
from checked X299 source and matching local `26B131` Apple inputs.

Dogansan reports two separate successful ADATA snapshots. On XID `10314`,
the `iconservicesagent`-only helper was mapped live. The
[per-user IconServices/Dock cache recovery](RENDERBOX-TRIAL.md#recover-stale-iconservices-and-dock-icon-caches)
then restored all Finder, Dock and application icons. On XID `11402`, the
broader RX 6800 XT profile mapped in `MenuBarAgent`, `Dock`, `ControlCenter`
and `iconservicesagent`; it retains the `WindowServer` and System Settings
exclusions. The network/Wi-Fi menu bar icon and dropdown, live Dock
Calendar tile and Liquid Glass appeared and rendered smoothly in the initial
spot test. A later report of persistent Finder/Dock flicker supersedes any
claim of a permanent fix. XIDs `474`, `7214`, `8304` and `10314` remain
available as earlier snapshots. The [four installed-file hashes and
snapshot IDs](../../evidence/navi21-z790-renderbox-physical-20261219.json)
make this result reviewable.

Use the [RenderBox build, deployment and cache-recovery guide](RENDERBOX-TRIAL.md)
to reproduce the two-stage route. Those commands are for the exact
`26B131` / `AMD Radeon RX 6800 XT` candidate. They do not prove widget
behavior, other Navi 21 cards or long-uptime stability. Metal shader,
render/compute readback and OpenGL/OpenCL/VideoToolbox were checked later on
the RX 6800 XT. XIDs `17138` and `20575` report the OpenCL overlay and
MPSGraph adapter respectively, with mounted volumes through locally licensed
Paragon drivers. The exact results and limits are in the
[qualification report](../../evidence/navi21-z790-qualification-20261219.md).
