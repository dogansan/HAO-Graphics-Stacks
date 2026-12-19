# Polaris RX 560/570/580 on HAO Golden Gate `26B131`

**Status: offline userspace and HAO extensions-role candidate; no complete
HAO image or physical Polaris result.** This is a starting point
for testers with exact effective PCI IDs `1002:67df`, `67ef`, `67ff` or
`67e3`. The locally inspected Tahoe `25G342` KDK assigns `67df` to the
Ellesmere accelerator and the other three IDs to Baffin. These IDs can occur
under different retail names; some RX 560/570/580 variants use other IDs and
are outside this candidate. Confirm the original ID, revision, effective ID
and any spoof before testing. See the [read-only KDK report](../evidence/amd-navi23-polaris-kdk-25g342.json).

Polaris does **not** use the Navi 23/X6000 kernel path. The inspected KDK
matches these IDs in `AMDRadeonX4000.kext`, `AMD9500Controller.kext` and
`AMDRadeonX4000HWServices.kext`, with separate support dependencies. The
[PCI-binding audit](../docs/AMD-KERNEL-PCI-BINDING.md) confirms all three
personality groups for each of the four selected IDs; no plist match edit is
needed. This is separate from checking a linked BootKC or a physical card. The
Tahoe cache map contains `AMDMTLBronzeDriver` and the X4000 OpenGL library.
We built a matching five-bundle userspace overlay and an HAO extensions role
offline from `25G342`, with exact hashes, signatures and dependency checks.
The role has not been assembled into a full HAO image or booted on Polaris.
Therefore this page does **not** offer a proven bootable graphics stack.

## Repeat the read-only donor check

Use one of `67df`, `67ef`, `67ff` or `67e3` for the *effective* device ID:

```sh
python3 tools/amd_family_preflight.py \
  --kdk /path/to/KDK_26.7.3_25G342.kdk \
  --family polaris --device-id 67df > polaris-kdk-report.json
```

The report verifies the three matching kernel personalities, x86_64
executables, support kexts and the controller's graphics-control dependency.
It does not prove display, Metal or macOS 27 compatibility.

## Build the local HAO candidate

Follow the [shared offline build and role-binding procedure](../docs/AMD-LEGACY-HAO-ROLE.md)
with `polaris-67xx`. It builds the Bronze/X4000 userspace files from the
owner's matching `25G342` donor, packages them into a new HAO extensions
role, and records the role in a *separate board-specific* HAO recipe. The
[offline evidence](../evidence/polaris-userspace-hao-role-offline-25g342.json)
records the locally built overlay and role hashes. Eight cache executables
were added and seven existing signed files changed. The pinned extractor's
Bronze image needed an exact, address-checked repair of 362 symbol-section
indices before it passed structural checking. No Apple binary is in Git.

The image builder must still verify X4000/AMD9500 kernel binding and the
matching EFI; a physical tester must then check display output and GPU
acceleration. The same role is a family-level input, while the EFI and HAO
target remain board-specific.

## Separate RenderBox source candidate

The `polaris-67xx` variant stages the X299 destination-copy **source** with
a fail-closed PCI guard for the four IDs above. It does not contain Apple's
RenderBox framework, a Polaris driver or an EFI:

```sh
python3 tools/stage_amd_family_renderbox.py \
  --x299 /path/to/HAO-X299 \
  --variant polaris-67xx --profile iconservices \
  --output /path/to/new/polaris-iconservices-source
```

The [source staging record](../evidence/polaris-67xx-renderbox-source.json)
records the exact X299 inputs and resulting source hashes. The generated
source compiled locally for x86_64; its drawing behavior remains untested.

This source candidate is **not ready for physical deployment** until a
Polaris Golden Gate installation reaches a visible accelerated desktop and
the [read-only framebuffer probe](../tools/navi21_renderbox_probe.m) has
measured its actual destination-read behavior. The probe accepts the exact
Metal device name despite its historical file name. If the measured path
calls for a destination copy, the generated source can be built against the
owner's matching `26B131` cache and RenderBox resources, then tried in a
recoverable IconServices-only snapshot. A separate status-host trial would
follow only after the first result is understood. No RX 6800 XT or Radeon
VII binary should be copied onto this family.

**Next implementation gate:** build and audit a board-specific HAO image,
verify X4000/AMD9500 collection binding, and obtain a physical display,
shader/readback and RenderBox probe result. The offline role alone cannot
establish any of those results.
