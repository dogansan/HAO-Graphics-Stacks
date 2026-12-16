# Original sources and their terms

The root [MIT licence](LICENSE) covers documentation and original code written
for this support repository, including our original Radeon VII helper binaries
identified in their own directory. It does not relicense upstream drivers,
firmware, Apple components or the HAO runtime. A PR that imports third-party
code must keep its original licence and all required notices in that driver
directory. Different licences may coexist here; one blanket licence cannot
replace them.

| Source | Exact input currently reviewed | Licence/handling |
| --- | --- | --- |
| [HAO Patcher](https://github.com/lythka/hao-patcher) and [HAO Runtime](https://github.com/lythka/hao-runtime) by lythka and contributors | HAO-X299 documents its own pinned revisions; the [HD 4000 source](https://github.com/lythka/hao/tree/b3367205d7244fb4289a186cb487fea3f3a40235) is pinned at `b3367205d7244fb4289a186cb487fea3f3a40235`. | Original HAO code is MIT. Apple and OCLP driver inputs keep their own terms; no HD 4000 binary is copied here. |
| [litemint09's HP ProDesk HAO port](https://github.com/Litemint09/HaoPatcher-HP-Prodesk-400-G3-Mini/tree/d056d06687281f3ef8f39d206e777b67e335d74e) | HD Graphics 630 (`8086:5912`) source and reported desktop result at `d056d06687281f3ef8f39d206e777b67e335d74e`. | Its original scripts and documentation are MIT; linked rather than copied. Apple, HAO, OCLP and other third-party inputs remain under their own terms. |
| [litemint09's Broadwell HAO walkthrough](https://github.com/Litemint09/HowTo-Hao-Patcher/tree/f27091f4681fe59669c3660a634413e88b5fa9e6) | HD Graphics 5500 (`8086:1616`) generic-image boot report and hardware record at `f27091f4681fe59669c3660a634413e88b5fa9e6`; no GPU acceleration claim. | No repository licence was present at this pin; link only, with no content imported. |
| [NullMoth driver source](https://github.com/nullmoth/nvidia-macos-driver/tree/v3.3) by NullMoth Systems | v3.3, commit `8e5351e1367fa00663312415f3a371cf7aebfa05` | Its relevant `package/` source is under [PolyForm Noncommercial 1.0.0](https://github.com/nullmoth/nvidia-macos-driver/blob/v3.3/LICENSE). Noncommercial redistribution is permitted by that licence if its terms and required notice travel with the copy. This draft currently links the source; a future import must retain the licence and audit any incorporated dependencies. |
| [RX4Darwin AMDRadeonRDNA4](https://github.com/RX4Darwin/AMDRadeonRDNA4.kext/tree/v0.5.0) by its contributors | v0.5.0, commit `46310422da175493ecb1198cc0410781b78334eb` | The [driver repository licence](https://github.com/RX4Darwin/AMDRadeonRDNA4.kext/blob/v0.5.0/LICENSE) is BSD-3-Clause and permits source and binary redistribution with the required copyright, licence and disclaimer. Dependencies and firmware have [separate notices](https://github.com/RX4Darwin/AMDRadeonRDNA4.kext/blob/v0.5.0/docs/licenses.md) that must travel with a built package. This draft currently links the author’s source and releases. |
| Apple Tahoe `25G342` donor | Locally obtained installer, SHA-256 `3d9551b7a18c1fa2f86e7002a132ec3db34d7915fa842cb1e890480b51be4ef3` | Apple-proprietary input. No Apple kext, cache, driver bundle or modified Apple binary is hosted here. |

An HAO-specific future release should list each included file, origin, exact
version, hash and applicable notice. A single repository licence cannot cover
unrelated third-party and Apple components.

## Direct packaging versus linking

We may host a **candidate source package** from NullMoth or RX4Darwin without
claiming a physical HAO test, provided its own licence and all applicable
third-party notices are included. A prebuilt driver requires a file-by-file
inventory of incorporated code and firmware, exact source revision, build
recipe, SHA-256 and the corresponding licence texts. Do not copy an upstream
release archive merely because the top-level source licence allows it.

Candidate means *available to experimenters*, not *working on Golden Gate*.
Only a report from a user with the exact GPU and macOS build can advance a
candidate to a physically tested entry. Apple driver binaries and modified
Apple bundles remain local donor inputs, not repository assets.
