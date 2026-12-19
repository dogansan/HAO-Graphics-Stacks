#!/usr/bin/env python3
"""Install the published Z790 audit as HAO target data before staging a new kit.

This changes only pipeline/targets/z790_navi21.json in a pinned HAO checkout.
It does not touch an existing image, EFI partition, or physical disk.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


HAO_COMMIT = "b3367205d7244fb4289a186cb487fea3f3a40235"
AUDIT_SHA256 = "a1ef1eb75262dad5be77e67ba1b357a6fabe89fc30f664877b392ff62bcd16df"
HISTORICAL_FINAL3_AUDIT_SHA256 = "eb97f2f883be3b11237df2c0027a200d5e04f5af41aa790075dc9d2a7c686ca4"
PRE_LANGUAGE_AUDIT_SHA256 = "ad9158f028328bd6b2a5b1fd8eaf944fbb1d68ddfcbc2481ce35ca2f6140bf0c"
BASE_SHA256 = "8c7fda3f9b389ce6a278eaef4f4b73ee29c3b6ee6b69347ededf419ccbb12814"
AUDIT = Path(__file__).with_name("z790-target-audit.json")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hao", type=Path, default=Path.home() / "z790-hao-work/hao-patcher")
    args = parser.parse_args()
    hao = args.hao.resolve(strict=True)
    head = subprocess.check_output(["git", "-C", str(hao), "rev-parse", "HEAD"], text=True).strip()
    if head != HAO_COMMIT:
        parser.error("HAO checkout is not at the pinned commit")
    raw_audit = AUDIT.read_bytes()
    if sha256(raw_audit) != AUDIT_SHA256:
        parser.error("published Z790 audit checksum changed")
    audit = json.loads(raw_audit)
    if len(audit.get("opencore_reasons", {})) != 33 or len(audit.get("kext_provenance", {})) != 7:
        parser.error("published Z790 audit is incomplete")
    path = hao / "pipeline/targets/z790_navi21.json"
    target = json.loads(path.read_text())
    before = target.get("platform_data")
    target["platform_data"] = {}
    if sha256((json.dumps(target, indent=2) + "\n").encode()) != BASE_SHA256:
        parser.error("Z790 target differs from the published base outside platform_data")
    old_hash = sha256((json.dumps(before, indent=2) + "\n").encode()) if before else None
    if before not in ({}, audit) and old_hash not in (
            HISTORICAL_FINAL3_AUDIT_SHA256, PRE_LANGUAGE_AUDIT_SHA256):
        parser.error("Z790 target has other platform data; refusing to overwrite it")
    target["platform_data"] = audit
    desired = (json.dumps(target, indent=2) + "\n").encode()
    if path.read_bytes() != desired:
        temporary = path.with_suffix(".json.z790-new")
        temporary.write_bytes(desired)
        temporary.replace(path)
        print("Installed 33 Z790 reasons and 7 kext inventories into target data")
    else:
        print("Z790 target data already matches the published audit")
    print("Target SHA-256:", sha256(path.read_bytes()))


if __name__ == "__main__":
    main()
