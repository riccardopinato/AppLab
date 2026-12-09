# Portafoglio Google Play — tutte le app App Factory (09/12/2026)

**Ambito:** 45 repository accessibili, 31 app/prototipi potenzialmente distribuibili, 14 repository infrastrutturali o di riferimento. Origine: ricognizione GitHub e PDF «Checklist burocratica Google Play Store — App Factory», 09/12/2026.

**Confine di autorità:** `apps.json` è un inventario **SOURCE_ONLY_ADVISORY**. Nessuna certificazione Play, firma, prova fisica, attestazione GDPR o autorizzazione di release è deducibile da un manifest o dal CI verde. La dashboard dei 100 controlli resta distinta e contiene solo gli snapshot immutabili in `integration/store-readiness/apps.json`.

| Coorte osservata il 09/12/2026 | N | Stato esatto |
|---|---:|---|
| Release Kit storico già nel registro AppLab | 10 | `ON_MAIN_DECLARATION` — attuale cohort dei 100 controlli; non certificato |
| Nuovo Release Kit **acquisito in AppLab** | 15 | `MAIN_MANIFEST_IN_APPLAB_SNAPSHOT` — SHA main e blob manifest verificati, **acquisito** nel registro SHA-pinned dei 100 controlli |
| Nuovo Release Kit ancora in PR | 1 | `OPEN_PR_NOT_ON_MAIN` — non su main |
| Progetti non ancora rilasciabili, staging **già mergiato** | 5 | `STAGING_ON_MAIN` — niente identità Android verificata |
| Progetti non rilasciabili, staging ancora in PR | 0 | `STAGING_PR_NOT_ON_MAIN` — niente manifest v1 inventato |
| Infrastruttura / donor / referenze | 14 | Fuori dal conteggio delle app Play |

**Tracciabilità:** ogni riga applicativa conserva lo SHA `main` osservato. Per le 15 integrazioni nuove già su main conserva anche `manifest_blob_sha` e la PR storica marcata `MERGED`. Non usare lo SHA della PR come SHA di main. `proposal_pr_state` è una fotografia GitHub, non una verifica live né una certificazione.

## Package Android generati e cinque PR di Release Kit aggiuntive

Wonderlog, Notes Ecosistema, GalleryDrift, Adaptive Landscape e Corpo Umano hanno identità Android deterministiche tramite Gradle/Flutter e workflow di generazione: non è corretto ignorarle solo perché l'Android tree non è persistito. Le PR sono **proposte**, non prove di AAB firmato o QA fisica. Nuovo percorso:
- Wonderlog `com.aistudio.wanderlogmemories.pqrzmx` — conservare la compatibilità legacy Room/Drift e la firma;
- Notes Ecosistema `it.notes.ecosystem.lymlyc` — verifica Flutter e patch del package;
- GalleryDrift `com.riccardopinato.gallerydrift` — distinguere foto private e contenuti artistici;
- Adaptive Landscape `it.riccardopinato.adaptive_landscape` — bootstrap Flutter deterministico;
- Corpo Umano `com.riccardopinato.edu_01` — org e project_name fissi nel workflow.

## Rischi P0 da non eliminare

1. **FrameLab:** `app-fotografia` e `FrameLab-Google-AI-Studio` utilizzano entrambi `com.framelab.framelab`. Pur avendo ora il Release Kit su main, la collisione di identità resta: scegliere il consumer di distribuzione senza cambiare arbitrariamente package o signing.
2. **CamperBoss:** targetSdk 35 sul main osservato; la PR #34 propone 36. Il manifest burocratico e l'upgrade non valgono finché non risultano su main, con CI e collaudo pertinente.
3. **World Days:** `release_hold=true` vincolante. Il lavoro documentale non autorizza firma, pubblicazione o attivazione commerciale.

## Ordine corretto dei passaggi

1. Verificare le 8 PR Android ancora aperte e 4 di staging mediante CI/review/exact-head, conservando i blocchi effettivi.
2. Per le 11 app col nuovo manifest su main, leggere i byte da quel `source_main_sha`, controllare il `manifest_blob_sha` e prepararne gli snapshot immutabili senza falsi PASS. **Questa PR non amplia la dashboard storica né ne dichiara completata l'acquisizione.**
3. Soltanto dopo, estendere esplicitamente `integration/store-readiness/apps.json`, `reports.json`, i test e `store_operations.py` con i nuovi manifest. Non cambiare in modo tacito `10` in `18` negli indicatori e non confondere un'integrazione di schema con prove Play.
4. App prive di source Android distribuibile rimangono in staging, senza ID, URL Privacy, Ads, acquisti, certificazioni o chiavi inventate.
5. Il titolare mantiene le decisioni fiscali, identità merchant/trader, fasce di età, contatti e invii Play Console. Verificare le policy ufficiali correnti prima di un invio.

Controllo: `python3 scripts/check_play_portfolio.py`, poi `python3 -m unittest discover -s tests/store_readiness -v`. **Nessuna spunta è prova indipendente**.

## Acquisizione storica snapshot 21 app — 09/12/2026

Le 11 Release Kit già su main sono ora `MAIN_MANIFEST_IN_APPLAB_SNAPSHOT`: l'inventario dettagliato conserva lo stesso `source_sha` e `manifest_blob_sha`. L'identità dei documenti non prova QA, privacy, firme, Play o status di release. Restano 5 PR Release Kit non acquisite e 5 progetti di staging. Zero certificazioni indipendenti. Il blocco World Days è invariato.

## Reconciliation P1 — 25 app con Release Kit acquisito

Integrazioni su main e snapshot immutabili: Notification-Control#38, Phone-Guard#15, Adaptive-Landscape-Android#43, GalleryDrift#26. `MAIN_MANIFEST_IN_APPLAB_SNAPSHOT` = 15; `ON_MAIN_DECLARATION` = 10. Totale 25 app in dashboard, 2.500 controlli, zero PASS indipendenti.

CamperBoss#34 rimane `OPEN_PR_NOT_ON_MAIN` fino a verifica completa CI e merge espressamente consentito dal proprio `AGENTS.md`. Il primo AppLab gate è fallito scaricando/installando Android NDK: errore ZIP di `sdkmanager`, non difetto Dart provato; retry avviato separatamente.

Cozy Game, Magnetometro, Gitiasei, desktop-tutorial e Neon Arcade Runner risultano ora `STAGING_ON_MAIN`, con SHA di main e Git blob del file `STAGING.json`. Le dichiarazioni di origine `staging_source_sha` possono precedere il commit di merge, e NON sono artefatti firmati. Nessun package ID Android inventato. Si mantiene il blocco pubblicazione World Days e la collisione di identità FrameLab.
