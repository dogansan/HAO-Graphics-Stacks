# Apple donor candidates: Polaris, Vega 10 and Navi 10/21/23

**Status:** donor inventory, with separate research records for
[Navi 23 `73ff`](NAVI23.md), [Polaris `67df`/`67ef`/`67ff`/`67e3`](POLARIS.md)
and [Vega 10 `687f`](VEGA10.md).
None of these families has a physical HAO Golden Gate `26B131` result in this
repository. No installable Apple driver binary is included here.

| Discrete AMD family | Example cards | PCI ID observed in our Tahoe `25G342` donor |
| --- | --- | --- |
| Polaris | RX 560/570/580/590, depending on board | `1002:67df`, `67ef`, `67ff`, `67e3` in X4000/AMD9500 kernel personalities; verify the exact effective ID. RX 580 2048SP and RX 590 GME are exceptions. |
| Vega 10 | Vega 56/64 | `1002:687f` in three kext plists. |
| Navi 10 | RX 5700/5700 XT | `1002:731f` in three kext plists. |
| Navi 21 | RX 6800/6800 XT/6900 XT/6950 XT | `1002:73bf` in three kext plists; `73af` in framebuffer only; `73a5` absent. |
| Navi 23 | RX 6600/6600 XT/6650 XT | `1002:73ff` in three kext plists; `73ef` absent. |

The plists are **not standalone drivers**. The inspected Tahoe system-image
kext directories were missing executables, but the locally obtained
`KDK_26.7.3_25G342.kdk` contains x86_64 executables for the matching
Navi 21, Navi 23, Polaris and Vega 10 kernel personalities, support kexts and
Apple graphics-control dependencies. The [read-only kernel report](../evidence/amd-navi23-polaris-kdk-25g342.json)
records the Navi 23 and Polaris checks. Matching userspace components,
family-specific HAO integration and a physical boot still need separate
work. The [HAO-X299 donor/build guide](https://github.com/kgp-macPro/HAO-X299/blob/main/docs/BUILD.md)
is the reference for preparing those inputs. The
[earlier-macOS AMD compatibility guide](https://github.com/dortania/GPU-Buyers-Guide/blob/master/modern-gpus/amd-gpu.md)
helps distinguish models and device IDs, but does not prove Golden Gate HAO
support.

For a new result, record the exact PCI ID and revision, identify every
dependent kernel/userspace file, build against `26B131` and submit the
physical report via [CONTRIBUTING](../CONTRIBUTING.md). Please do not attach
Apple-derived binaries to a PR.
