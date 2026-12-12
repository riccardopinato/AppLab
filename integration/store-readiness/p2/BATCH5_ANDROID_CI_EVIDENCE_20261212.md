# P2 — Quinto lotto Android (12/12/2026)

**Solo evidenze tecniche CI; nessun gate Google Play certificato.**

Registro: `BATCH5_ANDROID_CI_EVIDENCE_20261212.json`.

| Applicazione | PR | Stato CI alla verifica | DEX locali non compressi | Merge |
|---|---|---|---:|---|
| Tabletop Motion Alarm | #13 | SUCCESS | 34.095.948 byte, APK **debug** | `fed2f15c79b934b626ef1ae3b264d1907d243216` |
| TasteAI | #15 | In esecuzione | Non disponibile | Non integrata |
| FocuSense | #11 | In esecuzione | Non disponibile | Non integrata |

La cifra di Tabletop è misurata sul pacchetto debug compilato in CI e non è direttamente confrontabile con la dimensione DEX di un bundle commerciale ottimizzato. La prova è il workflow `48974832205`, report artifact `16617255578`, su source PR `e42f52ef7e405aa3f0d45567a08ae83c26c24298`.

TasteAI e FocuSense rimangono nel registro come **PENDING**, senza attribuire una misurazione non confermata. Il registro andrà riconciliato dopo la conclusione delle rispettive CI.

Rimangono esclusi dalla certificazione: AAB commerciali esatti, firma release, memoria RSS+swap P90 e bitmap su dispositivi reali, manifest finali/privacy/Play Console. Nessun gate Store promosso.
