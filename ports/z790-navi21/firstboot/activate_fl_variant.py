#!/usr/bin/env python3
"""Register the measured X299-equivalent firmlink tool on dogansan's Tahoe host.

This changes only the local HAO fl input row and adds a symlink into its store.
It does not build an image, touch an EFI or select a physical disk.
"""

import argparse
import hashlib
import os
from pathlib import Path
import plistlib
import subprocess


PINNED = "b3367205d7244fb4289a186cb487fea3f3a40235"
CANONICAL = "b4fb876f0d60f5f63c274fa9115be1196575b0f5f1037fa94b23f53ca8f7140e"
VARIANT = "8c40ed1edb2d7adc5ecd3d23f25e1696100ae90b90f27cf78157aca5fd3277fd"
SOURCES = {
    "fl.c": "94372cc0ab331c766f3bbaefb308a22a793d137e5f993208aa2c9cc1523d788c",
    "ent.plist": "0e9552e2ab1a0283c2f7f2a04137d6b1c0dc8f40d3c9f0146ab35ecd51b992fa",
}
ORIGINAL = "store/artifacts/fl-53815151/fl"
LOCAL = "store/artifacts/fl-z790-xcode26.5/fl"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hao", type=Path, default=Path.home() / "z790-hao-work/hao-patcher")
    parser.add_argument("--scratch", type=Path,
                        default=Path(os.environ.get("Z790_SCRATCH", "/Volumes/HAOBUILD")))
    parser.add_argument("--apply", action="store_true", help="register the checked variant locally")
    args = parser.parse_args()
    hao = args.hao.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    check(output("git", "-C", str(hao), "rev-parse", "HEAD") == PINNED,
          "HAO source is not the pinned commit")
    candidate = scratch / "z790-hao-inputs/hao-helper-fl/fl"
    check(candidate.is_file() and not candidate.is_symlink() and sha(candidate) == VARIANT,
          f"fl output absent or unlike the independently measured X299 build: {candidate}")
    source = hao / "pipeline/unpack/pristine-tools"
    for name, expected in SOURCES.items():
        check(sha(source / name) == expected, f"HAO fl source changed: {name}")
    check(output("lipo", "-archs", str(candidate)).split() == ["x86_64", "arm64"],
          "fl is not the expected x86_64 + arm64 binary")
    subprocess.run(["codesign", "--verify", "--strict", str(candidate)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    signature = subprocess.run(["codesign", "-d", "--entitlements", ":-", str(candidate)],
                               check=True, capture_output=True)
    xml = signature.stdout + signature.stderr
    begin = xml.find(b"<?xml")
    end = xml.find(b"</plist>", begin) + len(b"</plist>")
    check(begin >= 0 and end >= len(b"</plist>")
          and plistlib.loads(xml[begin:end]).get("com.apple.private.apfs.set-firmlink") is True,
          "fl lacks the firmlink entitlement")
    rowfile = hao / "pipeline/inputs/common/fl"
    row = rowfile.read_text()
    canonical = f"{CANONICAL} {ORIGINAL}"
    variant = f"{VARIANT} {LOCAL}"
    check(row.count(canonical) == 1 or row.count(variant) == 1,
          "HAO fl lock differs from the documented canonical or local variant")
    destination = hao / LOCAL
    if os.path.lexists(destination):
        check(destination.is_symlink() and destination.resolve() == candidate.resolve(),
              "Existing fl store destination differs; preserving it")
    print(f"Verified source-built fl: {VARIANT}")
    print(f"Canonical HAO fl remains recorded: {CANONICAL}")
    if not args.apply:
        print("Read-only check passed; add --apply to register this variant")
        return
    if canonical in row:
        updated = ("# Z790 Tahoe-host fl variant; exact binary independently measured in the X299 build.\n"
                   f"# Original HAO release pin: {canonical}\n" + variant + "\n")
        rowfile.write_text(updated)
    if not os.path.lexists(destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.symlink_to(candidate.resolve())
    check(sha(destination) == VARIANT, "Post-registration fl hash differs")
    print("Local HAO fl row registered; no image, EFI or physical disk changed")


if __name__ == "__main__":
    main()
