# P2 — Settimo lotto Android (12/12/2026)

**Solo evidenze tecniche CI: zero gate Google Play certificati.**
Registro: `BATCH7_ANDROID_CI_EVIDENCE_20261212.json`.

| Applicazione | PR | Stato CI alla verifica | DEX locali non compressi | Merge |
|---|---|---|---:|---|
| Send to PC | #77 | SUCCESS | 6.061.196 byte, APK slim interno | `4c7a6dddf1f541b849174932f3310e4dc83b6269` |
| Pocket Guard | #14 | SUCCESS | 34.281.248 byte, APK debug | `dc9b739d5c54926afb43337e5f60041ed2192894` |
| Deskland | #45 | SUCCESS (Android e Web) | **1.068.684 byte**, APK ARM64 release-mode interno | `b5693197e3e6643fae963df57f00998080a1752d` |

Send to PC: run `48987618177`, report artifact `16621668863`. Pocket Guard: run `48987621590`, report artifact `16622571285`. Le misure si riferiscono agli APK del test della PR, non a un AAB Store firmato né a un rebuild certificato del commit `main`.

Deskland: run `48987625462`, DEX artifact `16622711812`, APK interni artifact `16622139582`. La pipeline Android + Web ha completato con successo, con deploy Pages saltato sulla PR come previsto. Il valore DEX è misurato sull'APK ARM64 release-mode **non firmato Play**. La PR #45 è stata integrata. Nessun gate Store promosso.

Restano aperti test fisici, memoria P90 RSS+swap, permessi/manifest finali, firma commerciale, privacy, Data Safety e approvazioni Play. World Days rimane in HOLD.
