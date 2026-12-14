# P2 — Copertura tecnica del portafoglio (14 dicembre 2026)

**22/24 app con DEX locali misurati su artefatti CI**, conteggiati sul registro canonico `integration/store-readiness/apps.json` e sui lotti 2–8. Questo NON significa che 20 app siano conformi a Google Play: **0 gate Store certificati**.

- FrameLab: recuperati **532.996 byte DEX** dal file `dex-report.json` originale dell'artefatto CI `16510994706`, `source_sha=3e3d825c319dad429ee039d520df6c31dbd6ffa2`. Riconciliato anche `BATCH2_ANDROID_CI_EVIDENCE_20261211.json`.
- CashMate AI: PR #8 **MERGED** (`af32524df48e7ed5c95438dd913f92259f1cd35b`), CI PASS; **84.322.528 byte DEX** sull'APK debug; report `16735603553` (run `49258332056`).
- PDF Unifier: PR #6 **MERGED** (`f8d3c27bba3456a718a6a31cc6373bfcad5ab903`), CI PASS dopo correzione di due test Robolectric a SDK 35; **91.909.336 byte DEX** sull'APK debug con chiave CI effimera, report `16761575768` (run `49303923668`).
- Anna's Diary: PR #382 aveva solo controlli sorgente. Audit dimensione APK `android-size-audit.yml` tramite `workflow_dispatch` non eseguito; **nessun DEX dichiarato**.
- World Days: **HOLD** pubblicazione. Non rimuovere il blocco né promuovere i gate Play.

Fonte strutturata: `PORTFOLIO_CI_DEX_COVERAGE_20261214.json`. Le misure DEX debug, QA e release-mode interne non sono automaticamente confrontabili. Mancano ancora evidenze del candidato AAB commerciale, firma definitiva, P90 memoria fisica, privacy/permessi e verifica Play.
