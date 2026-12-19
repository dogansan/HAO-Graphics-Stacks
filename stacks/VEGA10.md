# Radeon RX Vega 56/64 (`1002:687f`) on HAO Golden Gate `26B131`

**Status: Tahoe kernel-donor and guarded RenderBox source candidate only.**
There is no complete Vega 10 userspace overlay, board-specific HAO image or
physical Golden Gate result here. Radeon VII is Vega 20 and has a separate
physical [X299 result](RADEON-VII.md); that result does not qualify Vega 10.
Check the card's original and effective PCI IDs and revision before using
this page. Other Vega 10 IDs are outside this first candidate.

## Read-only donor check

The inspected `25G342` KDK matches `1002:687f` in
`AMDRadeonX5000.kext` (`AMDVega10GraphicsAccelerator`),
`AMD10000Controller.kext` and `AMDRadeonX5000HWServices.kext`. Their x86_64
executables, support kexts and the controller's AGDC dependency passed the
[kernel inventory](../evidence/amd-vega10-kdk-25g342.json). Repeat it with
your own matching Tahoe KDK:

```sh
python3 tools/amd_family_preflight.py \
  --kdk /path/to/KDK_26.7.3_25G342.kdk \
  --family vega10 --device-id 687f > vega10-kdk-report.json
```

The Tahoe cache map also names `AMDRadeonX5000MTLDriver`,
`AMDRadeonX5000Shared`, X5000 OpenGL and video components. Their required
dependencies, executable subtypes and signatures have **not** been assembled
into a Vega 10 userspace candidate. An ID match or KDK pass does not prove a
bootable driver or accelerated display.

## Guarded RenderBox source

The `vega10-687f` variant stages the X299 destination-copy source with a
fail-closed Metal-device-to-PCI guard for the *effective* ID `1002:687f`:

```sh
python3 tools/stage_amd_family_renderbox.py \
  --x299 /path/to/HAO-X299 \
  --variant vega10-687f --profile iconservices \
  --output /path/to/new/vega10-iconservices-source
```

The [source record](../evidence/vega10-687f-renderbox-source.json) fixes the
X299 inputs and staged hashes. The generated source passed a local x86_64
syntax check. It has **no physical RenderBox result**. Do not copy the
Radeon VII RenderBox binary or profile onto a Vega 10 installation. First
reach a visible accelerated HAO desktop with a separate, recoverable EFI
and system snapshot, then run the
[framebuffer readback probe](../tools/navi21_renderbox_probe.m) with the
exact Metal device name. If the measured path needs destination copy, try
an IconServices-only source build on a separate snapshot before broadening
to status-item and Dock hosts.

**Next implementation gate:** complete the X5000 userspace overlay and HAO
kernel binding for Vega 10, prove physical display and shader/readback, then
qualify any RenderBox change on that card.
