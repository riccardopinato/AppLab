# P2 — Ottavo lotto Android (12/12/2026)

**Solo evidenze tecniche CI: zero gate Google Play certificati.**
Registro: `BATCH8_ANDROID_CI_EVIDENCE_20261212.json`.

| Applicazione | PR | CI | DEX locali non compressi | Merge su main |
|---|---|---|---:|---|
| Wonderlog | #34 | SUCCESS | 4.345.124 byte, APK ARM64 release-mode interno | `9b1286c8c85ada6c1ae750637d6dbd5379a249ec` |
| Notes Ecosistema | #113 | SUCCESS | 32.899.348 byte, APK debug | `320c2f55391219623671b713480b1f50a129a1e9` |
| Corpo Umano | #7 | SUCCESS | 856.316 byte, APK ARM64 release-mode interno | `02c8328f9d7ed635cfd6f9a732861e58c67b8ee9` |

Wonderlog: run `48989859112`, DEX artifact `16623483536`; Notes Ecosistema: run `48989863128`, DEX artifact `16623786626`; Corpo Umano: run `48989867181`, DEX artifact `16623610940`. La pipeline di Corpo Umano genera anche un AAB denominato Play Store, ma questa denominazione **non dimostra** firma e conformità alla pubblicazione.

Le tre PR sono state integrate solo dopo CI verde. Le misure si riferiscono agli APK del test della PR, non a un AAB commerciale firmato né a un rebuild certificato del commit `main`.

Restano aperti test fisici, memoria P90 RSS+swap, permessi/manifest finali, firma commerciale, privacy, Data Safety e approvazioni Play. World Days rimane in HOLD.
