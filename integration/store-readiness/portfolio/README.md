# Portafoglio Google Play — tutte le app App Factory (09/12/2026)

**Ambito:** 45 repository GitHub del titolare, 31 progetti di app o prototipi installabili in futuro, 14 repository di infrastruttura/riferimento esclusi dalla burocrazia Play. Fonte: ricognizione diretta `riccardopinato` e PDF «Checklist burocratica Google Play Store — App Factory», 09/12/2026.

**Importante:** questo inventario **NON sostituisce** la dashboard dettagliata Release Kit delle 10 app esistenti, i 100 controlli/app né la CI. `apps.json` è *source-only*: nessuna app è dichiarata Store Ready e nessun provider Play è stato interpellato.

| Coorte | Quantità | Significato |
|---|---:|---|
| Release Kit già su main | 10 | Inventario stabile pre-esistente; non certificazione Play |
| Release Kit nuovo via PR | 11 | Android applicationId identificato, PR in corso, 14 gate senza PASS, CI pinned |
| Staging di sviluppo via PR | 10 | Pacchetto Android non verificabile o progetto web/design; niente manifest v1 inventato |
| Infra/donor/riferimenti | 14 | Non sono singole app Android da caricare su Play |

## Due P0 trasversali

1. **FrameLab:** `app-fotografia` e `FrameLab-Google-AI-Studio` condividono `com.framelab.framelab`. Stabilire la source of truth di distribuzione; non cambiare identificativi o firme senza piano di aggiornamento. Entrambe le PR adottano un inventario, non certificano la doppia pubblicazione.
2. **CamperBoss:** targetSdk del main rilevato 35; la nuova PR #34 propone 36 con build/QA da verificare. Non attribuire API 36 al main fino al merge.

**World Days:** `release_hold=true` obbligatorio per tutto il portafoglio. Nessuna firma, APK, test fisico o Play può riprendere per semplice generazione di questa tabella.

## Flusso di riallineamento

- Dopo la CI/review delle PR, confermare i merge e aggiornare `source_main_sha`, `release_kit`, `proposal_pr` (conservare PR nei riferimenti di audit).
- Per un'app con manifest Release Kit su main, acquisire Git blob SHA e usare il processo immutabile AppLab prima di aggiungerla all'analisi dei 100 controlli; **non ampliare silenziosamente** i conteggi della dashboard esistente.
- Dove mancano package/Android source, lasciare il progetto in STAGING finché esiste una vera candidata.
- Mantenere account merchant/trader/fiscalità/contatti come decisioni del titolare; non inventare policy GDPR, certificazioni o attività Play Console.
- Eseguire `python3 scripts/check_play_portfolio.py` e i test in `tests/store_readiness` dopo ogni modifica.
