# Store Readiness — five-app onboarding wave, 9 December 2026

**Status:** ALL FIVE APP PRs MERGED; 10/10 AppLab source manifests ingested from immutable post-merge `main` SHA. Snapshot remains ADVISORY, not live and not Store certification. Existing AppLab source main baseline `90b85a13eb331ee478d6b6f19ffee5f0dcea43a1`; Factory Core `24971bfc4913d4d9be399c138185fb089e30c970`.

The five per-app Release Kit v1 declarations are prepared on branches, not merged into the corresponding main repositories at this checkpoint:

| Application | Repository | Candidate PR | Snapshot status until merge |
| --- | --- | --- | --- |
| Anna's Diary | riccardopinato/Agenda-per-Anna | [#380](https://github.com/riccardopinato/Agenda-per-Anna/pull/380) | NOT_STORE_READY (advisory only) |
| Art Drift | riccardopinato/ArtDrift-Infinite-Art-Gallery | [#139](https://github.com/riccardopinato/ArtDrift-Infinite-Art-Gallery/pull/139) | NOT_STORE_READY (advisory only) |
| World Days | riccardopinato/World-Days | [#279](https://github.com/riccardopinato/World-Days/pull/279) | NOT_STORE_READY (advisory only) |
| Cooking Anime | riccardopinato/CookingAnime | [#101](https://github.com/riccardopinato/CookingAnime/pull/101) | NOT_STORE_READY (advisory only) |
| TrailPath | riccardopinato/TrailPath | [#45](https://github.com/riccardopinato/TrailPath/pull/45) | NOT_STORE_READY (advisory only) |

Cooking Anime's former `riccardopinato/In-Cucina-con-gli-Anime` GitHub path redirects to the canonical `riccardopinato/CookingAnime`; inventory and static report use the canonical repository identity.

Only after each per-app PR passes exact-head checks and merges, pin the corresponding MAIN commit and exact Git blob SHA, read the checked-in manifest, add that immutable snapshot and regenerate `reports.json` using the canonical Core catalog. An unmerged branch, CI result, self-declared PASS or document alone must never create a trusted Store Ready state. **World Days owner hold on APK/signing/physical/Play release remains binding.**

## Source truth after adoption

- **Battery Guard** — riccardopinato/Battery_Guard@`86666e9678ecd2765283d263f05b0190b3b9afb1`, manifest Git blob `2f290c0d23b64555c0f1b1cef746d2f1e21daa56`, snapshots/Battery_Guard_manifest.json.
- **Android Omni Cleaner** — riccardopinato/Android-Omni-Cleaner@`59bbe00dd50e03b589b3826d545c1cd5fb3d5aae`, manifest Git blob `476a1a49bcba008dcf23810a5d8325988c111c26`, snapshots/Android_Omni_Cleaner_manifest.json.
- **Anna's Diary** — riccardopinato/Agenda-per-Anna@`42748e0a0fe484dfe710c29ca4643c1c5e964fe4`, manifest Git blob `f4c005a4e57396b4c01ab407307f0448199a6a48`, snapshots/Anna_manifest.json.
- **Art Drift** — riccardopinato/ArtDrift-Infinite-Art-Gallery@`7d8260a50c5639348b3bb7d7cce2313fbc4fb1e0`, manifest Git blob `9c113db79a811441bd700b24d9c229e7b8f6fe93`, snapshots/ArtDrift_manifest.json.
- **World Days** — riccardopinato/World-Days@`c0ffad54fe39c7c731f56db5ec3b9aaa74cd28c6`, manifest Git blob `80ae4400b730d6c0589d717525cf1c78d2072746`, snapshots/World_Days_manifest.json.
- **Cooking Anime** — riccardopinato/CookingAnime@`d9eac7337f977d15827b1593747acf3179e5a6d0`, manifest Git blob `85a152122e5b4810400a2824d248f47ad832fc6c`, snapshots/CookingAnime_manifest.json.
- **TrailPath** — riccardopinato/TrailPath@`cda2af9a7c583e4adeac7c5d522fbb447e91fa1f`, manifest Git blob `66341e1eb405a9e73553a2dfe25ef8db44d5e0ae`, snapshots/TrailPath_manifest.json.
- **Rotate 180°** — riccardopinato/180FlipCharge@`7de721f33b3013d19c48d20ee719988f232a90c8`, manifest Git blob `8491d4812d96f2013e9aef6e2915645bddeff7e1`, snapshots/180FlipCharge_manifest.json.
- **Send to PC** — riccardopinato/Send-to-pc@`8c88ca0f3d774b3c7892b07cad50e07f7acc5c0b`, manifest Git blob `3ca4598b456b4b48e385a2ea89d73262521bcc7f`, snapshots/Send_to_PC_manifest.json.
- **TasteAI** — riccardopinato/TasteAI@`3f9cd5d7abfe477f828396ae1dd99c4450b31923`, manifest Git blob `0c6df484404ae9cdd1cd2635b81b10a45e17bc71`, snapshots/TasteAI_manifest.json.

Checks in scope: ten verified snapshot Git blob identities; 100 unique controls per app; 14 Release Kit gate mappings; zero independently verified PASS; zero Store certifications. These are document integrity checks only, **not** release/device/Play evidence. Send to PC #72 is merged on main and source SHA refreshed, but v1.28.4 is signed QA on a separate unmerged branch — not Play ready. The World Days release hold remains binding.
