# Store Readiness — five-app onboarding wave, 9 December 2026

**Status:** IN PROGRESS; AppLab snapshot remains advisory and not live. Existing AppLab source main baseline `90b85a13eb331ee478d6b6f19ffee5f0dcea43a1`; Factory Core `24971bfc4913d4d9be399c138185fb089e30c970`.

The five per-app Release Kit v1 declarations are prepared on branches, not merged into the corresponding main repositories at this checkpoint:

| Application | Repository | Candidate PR | Snapshot status until merge |
| --- | --- | --- | --- |
| Anna's Diary | riccardopinato/Agenda-per-Anna | [#380](https://github.com/riccardopinato/Agenda-per-Anna/pull/380) | ONBOARDING_PENDING |
| Art Drift | riccardopinato/ArtDrift-Infinite-Art-Gallery | [#139](https://github.com/riccardopinato/ArtDrift-Infinite-Art-Gallery/pull/139) | ONBOARDING_PENDING |
| World Days | riccardopinato/World-Days | [#279](https://github.com/riccardopinato/World-Days/pull/279) | ONBOARDING_PENDING |
| Cooking Anime | riccardopinato/CookingAnime | [#101](https://github.com/riccardopinato/CookingAnime/pull/101) | ONBOARDING_PENDING |
| TrailPath | riccardopinato/TrailPath | [#45](https://github.com/riccardopinato/TrailPath/pull/45) | ONBOARDING_PENDING |

Cooking Anime's former `riccardopinato/In-Cucina-con-gli-Anime` GitHub path redirects to the canonical `riccardopinato/CookingAnime`; inventory and static report use the canonical repository identity.

Only after each per-app PR passes exact-head checks and merges, pin the corresponding MAIN commit and exact Git blob SHA, read the checked-in manifest, add that immutable snapshot and regenerate `reports.json` using the canonical Core catalog. An unmerged branch, CI result, self-declared PASS or document alone must never create a trusted Store Ready state. **World Days owner hold on APK/signing/physical/Play release remains binding.**
