# P2 — Quarto lotto Android (12/12/2026)

**Solo evidenze CI interne. Zero gate Play certificati.** Registro: `BATCH4_ANDROID_CI_EVIDENCE_20261212.json`.

| Applicazione | PR | Evidenza | DEX locali non compressi | Merge su main |
|---|---|---|---:|---|
| TrailPath | #47 | CI Android ed emulatore PASS; report artifact 16530369357 | 1.568.248 byte | `2ec332fa023500bdec3e5efbf828a0bf461d0461` |
| Rotate 180° | #25 | CI QA unsigned PASS; report artifact 16529619677 | 1.713.376 byte | `da0ea13eda1c180fe1f553300e200501708232b1` |
| Anna's Diary | #382 | Source checks PASS; audit manuale ARM64 run 49318035287 PASS (report 16769710082) | **5.873.876 byte** | `3c9706bf379968e0f9f9944027778ba08f842302` |

La compilazione release e i test emulatore di TrailPath sono interni alla CI e **non sostituiscono** le verifiche di dispositivo reale. Rotate 180° utilizza un APK QA non firmato; nessun controllo firma commerciale attribuito. Anna's Diary: dopo la PR #382, l'utente ha avviato esplicitamente il workflow manuale `android-size-audit.yml` sul commit `main` `3c9706bf379968e0f9f9944027778ba08f842302`: audit ARM64 PASS, APK interno con firma effimera, DEX 5.873.876 byte; nessuna distribuzione e nessuna firma Store.

Gli identificativi dei report e gli SHA del repository sono allegati nel registro JSON. Le misure CI riferite alla PR non costituiscono rielaborazione dell'artefatto post-merge su `main`.

**Restano aperti:** memoria P90 su dispositivi per fascia RAM/stato applicativo, prova su AAB commerciali esatti, firma pubblicazione, permessi e Data Safety in Play Console, owner/legal approvals e test fisici. World Days continua in HOLD. Nessuna dichiarazione Play o Store readiness è stata promossa.
