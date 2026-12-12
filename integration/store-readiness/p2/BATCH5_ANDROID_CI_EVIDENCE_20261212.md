# P2 — Quinto lotto Android (12/12/2026)

**Solo evidenze tecniche CI; nessun gate Google Play certificato.**

Registro: `BATCH5_ANDROID_CI_EVIDENCE_20261212.json`.

| Applicazione | PR | Stato CI alla verifica | DEX locali non compressi | Merge |
|---|---|---|---:|---|
| Tabletop Motion Alarm | #13 | SUCCESS | 34.095.948 byte, APK **debug** | `fed2f15c79b934b626ef1ae3b264d1907d243216` |
| TasteAI | #15 | SUCCESS, Android e iOS | 3.261.056 byte, APK QA ARM64 | `65a41ccfbc8df0bc248dab5e42f872aa689b13db` |
| FocuSense | #11 | SUCCESS | 46.834.860 byte, APK **debug** | `e812a824aebfd00c4137da6fcc25a82a77decdb3` |

La cifra di Tabletop è misurata sul pacchetto debug compilato in CI e non è direttamente confrontabile con la dimensione DEX di un bundle commerciale ottimizzato. La prova è il workflow `48974832205`, report artifact `16617255578`, su source PR `e42f52ef7e405aa3f0d45567a08ae83c26c24298`.

TasteAI e FocuSense hanno completato i controlli CI sulle PR e sono state integrate. TasteAI: workflow `48974829991`, report artifact `16617461083`. FocuSense: workflow `48974835726`, report artifact `16616634410`. Le misure si riferiscono agli APK del test della PR, non a un AAB Store firmato né a un rebuild certificato del commit `main`.

Rimangono esclusi dalla certificazione: AAB commerciali esatti, firma release, memoria RSS+swap P90 e bitmap su dispositivi reali, manifest finali/privacy/Play Console. Nessun gate Store promosso.
