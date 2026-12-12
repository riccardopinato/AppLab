# P2 — Sesto lotto Android (12/12/2026)

**Solo evidenze CI interne; zero gate Google Play certificati.**
Registro: `BATCH6_ANDROID_CI_EVIDENCE_20261212.json`.

| Applicazione | PR | Stato CI | DEX locali non compressi | Integrazione |
|---|---|---|---:|---|
| ParentsAI | #5 | Android debug + emulatore PASS | 71.241.564 byte — debug | MERGED `40dbd1e5892605aeba95570d2d8b83603d526f9e` |
| Phone Guard | #17 | Android + instrumentation PASS | 35.737.872 byte — debug | MERGED `83c8cc21a2f1e79cd62b4e8ee3ba76987da094ba` |
| Notification Control | #41 | Android CI PASS, Certified QA PASS; **AppLab FULL Runtime FAIL** | 3.705.008 byte — perfTest QA | **OPEN / DRAFT** |

L'AppLab FULL Runtime di Notification Control ha completato il flusso funzionale, ma il controllo **Multi-Screen Visual Journey** ha segnalato una regressione visiva ad alta confidenza (run `48976126972`, job `150640635431`). Non è dimostrato che sia causata dalla modifica al solo workflow DEX: la PR rimane comunque bloccata. Per indagare serve confrontare il report visivo e una verifica equivalente della baseline `main`.

I report tecnici conservano SHA PR, SHA di esecuzione e artifact ID. I DEX di ParentsAI e Phone Guard provengono da APK **debug** e non sono confrontabili direttamente con AAB release ottimizzati; il risultato di Notification Control riguarda il suo APK perfTest QA. Nessuno dei tre risultati conferisce conformità Play.

Restano aperti test fisici, memoria P90 RSS+swap, permessi/manifest finali, firma commerciale, privacy e approvazioni Play. World Days rimane in HOLD.
