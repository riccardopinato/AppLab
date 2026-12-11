# P2 — Batch 3 Android DEX evidence (11/12/2026)

**Evidence only:** no Google Play compliance, signed AAB authorization, device-memory P90, or independently closed Store gates.

Machine-readable ledger: `BATCH3_ANDROID_CI_EVIDENCE_20261211.json`.

| Application | Android PR | Exact CI scope | DEX uncompressed local | Integration |
|---|---|---|---:|---|
| Battery Guard | #22 | PR ARM64 **debug** APK | 21,948,628 bytes | merged (13b3478071020558803410584dca0503dced63b2) |
| Cooking Anime | #103 | Internal ARM64 APK, not Play AAB | 864,232 bytes | merged (6bc9bd94ff60c6e9385a54c0804c7249822809f8) |
| Android Omni Cleaner | #98 | Unsigned/internal QA release APK | 7,339,724 bytes | merged (7a4107083a917b701f2f9ad0200807e98aa3a51d) |

**Important:** Battery Guard's 21.95 MB debug DEX result is **not comparable** to optimized release/AAB DEX; do not score it as a Play failure. The CI measurements are pinned to PR-tested sources and GitHub artifact IDs, not retested at the new `main` merge commits.

For all three applications, the next gate needs exact AAB/build evidence, permission/dependency inventory, P90 Android vitals across RAM tiers and app states, device checks, privacy/Store approvals. Current certification count remains zero.

Android Omni Cleaner #98 initially failed because the new report assumed a fixed APK name. The corrected workflow reuses Phase 3 QA APK discovery and has since passed all three PR pipelines. The DEX value above is from the exact PR-test run 48774438602, report artifact 16517881590 (7,339,724 bytes). The main merge has been verified, but a production AAB and device measurements have not.
