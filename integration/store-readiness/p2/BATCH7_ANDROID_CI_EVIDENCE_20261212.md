# P2 — Settimo lotto Android (12/12/2026)

**Solo evidenze tecniche CI: zero gate Google Play certificati.**
Registro: `BATCH7_ANDROID_CI_EVIDENCE_20261212.json`.

| Applicazione | PR | Stato CI alla verifica | DEX locali non compressi | Merge |
|---|---|---|---:|---|
| Send to PC | #77 | SUCCESS | 6.061.196 byte, APK slim interno | `4c7a6dddf1f541b849174932f3310e4dc83b6269` |
| Pocket Guard | #14 | SUCCESS | 34.281.248 byte, APK debug | `dc9b739d5c54926afb43337e5f60041ed2192894` |
| Deskland | #45 | CI in esecuzione | **Non disponibile** | PR DRAFT, non integrata |

Send to PC: run `48987618177`, report artifact `16621668863`. Pocket Guard: run `48987621590`, report artifact `16622571285`. Le misure si riferiscono agli APK del test della PR, non a un AAB Store firmato né a un rebuild certificato del commit `main`.

Deskland è riportata come **PENDING**. La pipeline compila in CI APK interni ARM64 release-mode non firmati Play; non riportare DEX fino alla pubblicazione del report e al completamento del workflow.

Restano aperti test fisici, memoria P90 RSS+swap, permessi/manifest finali, firma commerciale, privacy, Data Safety e approvazioni Play. World Days rimane in HOLD.
