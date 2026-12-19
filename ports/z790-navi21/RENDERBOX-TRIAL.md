# Z790 RX 6800 XT: RenderBox source candidate and physical trial

**Status:** source port for review; no physical Navi 21 RenderBox result yet.
Dogansan's RX 6800 XT measured `framebufferRead=no`, explicit-copy
`0/256` mismatches and native-framebuffer `256/256` mismatches. This supports
testing the X299 destination-copy mechanism; it does not prove that the full
RenderBox shader interception works on Navi 21.

The [source staging tool](../../tools/stage_navi21_renderbox.py) checks exact
hashes of the current public X299 source, copies it into a new local work
directory, changes the Radeon VII guards to the **exact** Metal name
`AMD Radeon RX 6800 XT`, and keeps the original destination-copy,
reflection and fallback implementation. It removes one X299 account-specific
process exclusion. The default `status` profile retains the X299
System Settings and WindowServer exclusions, targets IconServices,
Control Center and MenuBarAgent directly, and also activates in other
RenderBox-using hosts such as Dock and widget processes. This is a candidate
for a **single separate ADATA snapshot**, with the booting XID `8304`
preserved. The `iconservices` profile remains available as a narrower
diagnostic if the broader candidate fails.

## Stage and build on the booted Golden Gate system

Set these three paths to the checked-out repositories on the Z790. The
`hao-patcher` checkout must still be at the pinned HAO commit
`b3367205d7244fb4289a186cb487fea3f3a40235`; local Z790 patches may be
applied without changing HEAD. The X299 source files must pass the hashes in
the staging tool. An altered local X299 clone is not a suitable source.

```sh
work="$HOME/z790-hao-work"
gfx="$work/HAO-Graphics-Stacks"
x299="$work/HAO-X299"
hao="$work/hao-patcher"
candidate="$work/renderbox-navi21-status-1"
cache=/System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld
resources=/System/Library/PrivateFrameworks/RenderBox.framework/Versions/A/Resources

sw_vers -buildVersion
git -C "$hao" rev-parse HEAD
git -C "$x299" status --short
test -f "$cache/dyld_shared_cache_x86_64"
test -f "$resources/default.metallib"
test ! -e "$candidate"
python3.14 -I -B "$gfx/tools/stage_navi21_renderbox.py" \
  --x299 "$x299" --output "$candidate" --profile status --build \
  --hao "$hao" --cache "$cache" --resources "$resources"
```

If the source, cache UUID, extracted RenderBox digest, shader resources,
three thread-local descriptors, SDK or code signature differ, the builder
stops. Do not weaken a failed check to force an overlay. This command
creates only `source/`, `source-record.json` and the four-file `overlay/`
inside the new work directory; it does not alter the ADATA System volume.
The overlay contains Apple-derived files and stays local.

Review the candidate and HAO's exact file plan before changing a snapshot:

```sh
cat "$candidate/source-record.json"
cat "$candidate/overlay/manifest.json"
diskutil apfs listSnapshots /
sudo python3.14 -I "$hao/tools/hao/hao" patch "$candidate/overlay" --live --dry-run
```

The dry run should list exactly the four RenderBox paths in the manifest:
`RenderBox`, `rbfix.dylib`, `Resources/default.metallib` and
`_CodeSignature/CodeResources`. If it names other paths, the previously
booting snapshot is unclear, or the dry run fails, stop and preserve the
output. Keep the existing EFI unchanged.

After reviewing that plan and confirming the existing ADATA fallback, the
physical trial uses the same local overlay with HAO live patch, followed by
one reboot:

```sh
sudo python3.14 -I "$hao/tools/hao/hao" patch "$candidate/overlay" --live --i-have-a-backup
sudo python3.14 -I "$hao/tools/hao/hao" patch --list --live
```

The snapshot must be new; **do not replace XID `8304`**. On the first boot,
check Finder/Dock app icons, Control Center, disabled Wi-Fi/Bluetooth menu
bar symbols, widgets, dynamic icons and System Settings separately. Record
whether the helper actually loaded in each relevant process and whether
RenderBox reports successful destination-copy draws. Report any fresh white
icons, crashes, lag or flicker; a loaded helper alone is not success.

If fresh icon renders work but old cached icons remain white, adapt the
[X299 per-user icon-cache recovery](https://github.com/kgp-macPro/HAO-X299/tree/main/tools/icon-cache)
to the Z790 helper identity. Do not run that X299 script unchanged: it checks
for its own `rbfix.dylib` and uses an X299-named backup directory. Preserve
Dock preferences and pinned apps; do not reset the entire Dock. If fresh
icons remain white, fix rendering before touching the caches.

Publish the source diff and sanitized hashes, snapshot ID, activation logs,
observed UI results and rollback. Do not publish the locally extracted Apple
framework or the private EFI credentials. The results determine whether the
broad profile can be retained or the `iconservices` diagnostic profile is
needed to isolate a fault.
