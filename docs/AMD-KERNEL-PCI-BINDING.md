# AMD kernel PCI matching on the pinned HAO build

**This is an offline source candidate, not a graphics success report.** The
read-only audit and two copied-kext amendment trials use Tahoe `25G342` KDK
inputs for HAO Golden Gate `26B131`. They do not prove a linked BootKC, a
booting GPU, acceleration or RenderBox on another card. The exact
[audit and amendment hashes](../evidence/amd-kernel-pci-binding-offline-25g342.json)
are published without Apple binaries.

| Effective AMD PCI ID | Intended candidate | Pinned KDK PCI personalities | Additional match edit |
| --- | --- | --- | --- |
| `73bf` | Navi 21 RX 6800 XT route | Accelerator, framebuffer and hardware services match | None; dogansan's Z790 result is specific to his `73bf` card. |
| `73af` | Navi 21 RX 6900 XT trial | Framebuffer matches; accelerator and hardware services do not | Add `0x73AF1002` to two exact personalities. |
| `73a5` | Navi 21 RX 6950 XT trial | None of the three selected Navi 21 kexts match | Add `0x73A51002` to accelerator, two framebuffer personalities and hardware services. |
| `73ff` | Navi 23 RX 6600/6600 XT trial | Accelerator, framebuffer and hardware services match | None. The HAO userspace role, board image and physical test are still open. |
| `67df`, `67ef`, `67ff`, `67e3` | Selected Polaris RX 560/570/580 trials | X4000 accelerator, AMD9500 controller and X4000 hardware services match | None. The [userspace role](AMD-LEGACY-HAO-ROLE.md) still needs a board image and physical test. |
| `687f` | Vega 10 RX Vega 56/64 trial | X5000 accelerator, AMD10000 controller and X5000 hardware services match | None. The [userspace role](AMD-LEGACY-HAO-ROLE.md) still needs a board image and physical test. |

Retail card names do not identify the effective PCI ID reliably. Record the
original ID, revision, effective ID after any OpenCore spoof, GPU path and
the exact donor build. Other IDs are outside this first trial.

## Reproduce the read-only audit

From a clean `HAO-Graphics-Stacks` checkout, point `KDK_EXT` at the owner's
matching KDK. The script checks the exact `IOKitPersonalities` names and
`IOPCIMatch` strings; for the three X6000 kexts it also requires the pinned
Info.plist hashes. It changes no file without `--apply`:

```sh
KDK_EXT=/path/to/KDK_26.7.3_25G342.kdk/System/Library/Extensions
for id in 73bf 73af 73a5 73ff 67df 67ef 67ff 67e3 687f; do
  python3 tools/amd_kernel_pci_binding.py --kext-root "$KDK_EXT" --device-id "$id"
done
```

## Optional `73af` / `73a5` image-build candidate

The amendment tool accepts `--apply` **only** for `73af` or `73a5`. It checks
the three unmodified `25G342` Info.plist hashes, changes only the missing
PCI tokens, then ad-hoc signs and verifies the modified kexts and nested
components. We tested both IDs on separate copies of the KDK kext trees.
The source is [here](../tools/amd_kernel_pci_binding.py). This is a
personality match candidate; the driver binary may still reject an unsupported
ASIC, and a match alone cannot wake a connector or establish Metal support.

For a **separate board-specific HAO checkout** already carrying the
[Z790-style board-reference patch](../ports/z790-navi21/hao-source-26b131.patch),
the [optional HAO source patch](../ports/z790-navi21/hao-amd-pci-binding-25g342.patch)
places the tool after the KDK merge and before `darwin27-kernel` builds the
BootKC. That order is necessary: HAO copies KDK kexts *after* the extensions
role, so a personality change confined to that role would be overwritten.
The patch adds no binding to the existing `73bf` Z790 target and leaves the
documented physical RX 6800 XT build unchanged.

```sh
GRAPHICS=/path/to/HAO-Graphics-Stacks
HAO=/path/to/board-specific/hao-patcher
git -C "$HAO" apply --check "$GRAPHICS/ports/z790-navi21/hao-amd-pci-binding-25g342.patch"
git -C "$HAO" apply "$GRAPHICS/ports/z790-navi21/hao-amd-pci-binding-25g342.patch"
```

In a **new target file** for the test card, select exactly one effective ID
at the top level, outside `platform_data`:

```json
"amd_pci_binding": {"device_id": "73af"}
```

Use `73a5` for the other trial. The HAO patch rejects every other value.
The board still needs its own EFI, target, recipe and locally obtained Apple
inputs. Build a new file image, inspect the final BootKC and EFI together,
and test only with a bootable fallback. Do not copy dogansan's Z790 EFI to
another board. No rebuilt BootKC or physical `73af`/`73a5` result is claimed
here. Report the exact device/revision, final kext and BootKC hashes,
IORegistry attach path, display/Metal results and rollback outcome before
considering a RenderBox test.

The `73ff`, Polaris and Vega 10 IDs already match the pinned KDK
personalities, so this HAO source patch must **not** be enabled for them.
Their outstanding work is to integrate the correct userspace role into a
board image, link and inspect its BootKC, and qualify the physical GPU.
