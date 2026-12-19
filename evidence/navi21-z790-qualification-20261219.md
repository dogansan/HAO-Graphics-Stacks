# Z790 / RX 6800 XT: contributor-reported post-boot qualification

Dogansan reports the following results on an ASUS ROG Maximus Z790 Dark Hero,
Core i5-14600K, Gigabyte RX 6800 XT (`1002:73bf`, revision `c1`), and a
dedicated ADATA SU630 running HAO Golden Gate `26B131` with Tahoe `25G342`
donors. DisplayPort drives a 3440 × 1440 display. These are physical results
reported by the tester, not independent measurements by this repository.
They extend the [first-boot and RenderBox record](../ports/z790-navi21/POST-BOOT.md).

| Area | Reported observation |
| --- | --- |
| Metal | Render readback matched 256/256 pixels; compute readback matched 64/64 words. Geekbench 7 Metal completed all 11 workloads, score 126,800, after a local MPSGraph heap adapter was installed. |
| OpenCL | `clBuildProgram` returned 0; readback matched 256/256 words. Geekbench 7 OpenCL completed after a 24-file `3425AMD` compiler overlay from the pinned donor. |
| OpenGL | Native X6000 driver returned the RX 6800 XT renderer and created accelerated RGB8 and RGB10 contexts. |
| VideoToolbox | H.264 and HEVC hardware sessions were selected and encoded probe frames. Sustained encode/decode was not tested here. |
| RenderBox and desktop | The earlier IconServices and wider RenderBox snapshots restored icons, menu bar graphics and the live Calendar tile. The tester initially reported that remaining artifacts disappeared after the MPSGraph adapter, but subsequently reported Finder/Dock flicker during some operations that persists until reboot. The trigger and long-uptime stability remain unmeasured. |
| Filesystems | An `msdos` EFI volume mounted; one exFAT test passed write/readback/eject. Separately licensed Paragon NTFS and extFS kexts loaded and their volumes mounted in Finder. Byte-level NTFS/extFS read/write verification is not included in the report. |
| Other software | Stock System Information, Chrome with a local launcher, and WhatsApp launched in the reported boot. |
| TCP PRR | `net.inet.tcp.prr=0` was active after reboot. This confirms the setting, not prevention of future panics. |

## Snapshot progression and selected installed hashes

The tester retained earlier System snapshots `474` (initial Navi 21), `7214`
(desktop), `8304` (Control Center), `10314` (IconServices RenderBox) and
`11402` (broader RenderBox). Snapshot `17138` added the OpenCL overlay; the
reported active snapshot `20575` added the MPSGraph heap adapter. These XIDs
identify this one APFS installation and are not portable build inputs.

| Installed component | Reported SHA-256 |
| --- | --- |
| `RenderBox` | `a483dbdde62ee3a14bb2566d25d3a6da068010fb6a03d6cf988a92a56c3d2048` |
| `rbfix.dylib` | `5f2422eb5a8f7857e74cb677ee8aa7fd12dbe591dc567aac090ee040ba0eb94a` |
| `AMDRadeonX6000MTLDriver` executable after local weak-link change | `3345adf37b0321b22c1a1d32d9e6a8ab602eca0239eb263cf6d5a5fb0b227e6e` |
| `libHAOMPSGraphHeap.dylib` | `9a0097258324799cbd0bdbdc372f6628f29bd05f98a442847a4ec2f8a3a6d4d0` |
| OpenCL `AMDil.dylib` | `34b1068f28b79b3867054381c228d8cc4985547ac869e9471a9216979c73eafb` |
| OpenCL `libCLVMAMDilPlugin.dylib` | `a97233b18d93a40aaa5b11849ceecf52e3119dc5cdc7c071f5b03ffa2e1aafae` |

The local adapter changes MPSGraph placement-heap requests from Shared to
Private for the RX 6800 XT. The tester reports a weak load of
`libHAOMPSGraphHeap.dylib` from the X6000 Metal bundle, a matching `26B131`
MPSGraph UUID/caller check, and local code signing. This report does **not**
publish the adapted source, complete OpenCL 24-file manifest, build receipts,
or probe logs. The hashes identify what the tester installed but do not yet
make those two post-boot adaptations independently reproducible. No Apple or
Paragon binary is redistributed here.

The live boot still includes `amfi_get_out_of_my_way=1`; removing
`amfi_force_policy=8` does not mean AMFI protection was restored. The
[shared Navi 21 RenderBox source candidate](../stacks/NAVI21-SHARED-RENDERBOX.md)
for RX 6900 XT and RX 6950 XT is a separate **untested** proposal. This
RX 6800 XT report does not validate those cards.

## Follow-up correction: persistent Finder/Dock flicker

After the report above, the tester clarified that some Finder and Dock
operations can start flickering which then remains until a reboot. Therefore
the initial claim of flicker being completely resolved applies only to the
earlier observed workload. The current RX 6800 XT desktop is **not** qualified
as flicker-free or stable over time. No permanent fix has been demonstrated,
and the report does not yet isolate RenderBox, MPSGraph, the app hosts or
WindowServer as the cause. The next useful evidence is the precise triggering
operation and whether restarting only Finder or Dock clears the symptom.
