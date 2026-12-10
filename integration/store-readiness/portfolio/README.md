# Portafoglio Google Play — tutte le app App Factory (agg. 10/12/2026)

**Ambito attivo riconciliato:** 44 repository (30 app/prototipi, 14 infrastruttura o riferimento) rispetto alla ricognizione GitHub del 09/12/2026. Un repository precedentemente contato, `app-fotografia`, non è più accessibile all'URL noto; resta come provenienza storica, non come app attiva. Questo è l'aggiornamento del precedente censimento, non una nuova ricerca globale di repository.

**Confine di autorità:** `apps.json` è un inventario **SOURCE_ONLY_ADVISORY**. Nessuna certificazione Play, firma, prova fisica, attestazione GDPR o autorizzazione di release è deducibile da un manifest o dal CI verde. La dashboard dei 100 controlli resta distinta e contiene solo gli snapshot immutabili in `integration/store-readiness/apps.json`.

| Coorte riconciliata al 10/12/2026 | N | Stato esatto |
|---|---:|---|
| Release Kit storico già nel registro AppLab | 10 | `ON_MAIN_DECLARATION` — attuale cohort dei 100 controlli; non certificato |
| Nuovo Release Kit **acquisito in AppLab** | 14 | `MAIN_MANIFEST_IN_APPLAB_SNAPSHOT` — SHA main e blob manifest verificati, **acquisito** nel registro SHA-pinned dei 100 controlli |
| Nuovo Release Kit ancora in PR | 1 | `OPEN_PR_NOT_ON_MAIN` — non su main |
| Progetti non ancora rilasciabili, staging **già mergiato** | 5 | `STAGING_ON_MAIN` — niente identità Android verificata |
| Progetti non rilasciabili, staging ancora in PR | 0 | `STAGING_PR_NOT_ON_MAIN` — niente manifest v1 inventato |
| Infrastruttura / donor / referenze | 14 | Fuori dal conteggio delle app Play |

**Tracciabilità:** ogni riga applicativa conserva lo SHA `main` osservato. Per le 14 integrazioni nuove già su main conserva anche `manifest_blob_sha` e la PR storica marcata `MERGED`. Non usare lo SHA della PR come SHA di main. `proposal_pr_state` è una fotografia GitHub, non una verifica live né una certificazione.

## Package Android generati e cinque PR di Release Kit aggiuntive

Wonderlog, Notes Ecosistema, GalleryDrift, Adaptive Landscape e Corpo Umano hanno identità Android deterministiche tramite Gradle/Flutter e workflow di generazione: non è corretto ignorarle solo perché l'Android tree non è persistito. Le PR sono **proposte**, non prove di AAB firmato o QA fisica. Nuovo percorso:
- Wonderlog `com.aistudio.wanderlogmemories.pqrzmx` — conservare la compatibilità legacy Room/Drift e la firma;
- Notes Ecosistema `it.notes.ecosystem.lymlyc` — verifica Flutter e patch del package;
- GalleryDrift `com.riccardopinato.gallerydrift` — distinguere foto private e contenuti artistici;
- Adaptive Landscape `it.riccardopinato.adaptive_landscape` — bootstrap Flutter deterministico;
- Corpo Umano `com.riccardopinato.edu_01` — org e project_name fissi nel workflow.

## Rischi P0 da non eliminare

1. **FrameLab:** repository canonico unico `FrameLab-Google-AI-Studio`, package `com.framelab.framelab`. Il precedente `app-fotografia` è escluso dall'inventario attivo dopo GitHub 404. La continuità dell'eventuale package/signing già distribuito e la situazione Play Console richiedono comunque prove indipendenti.
2. **CamperBoss:** targetSdk 35 sul main osservato; la PR #34 propone 36. Il manifest burocratico e l'upgrade non valgono finché non risultano su main, con CI e collaudo pertinente.
3. **World Days:** `release_hold=true` vincolante. Il lavoro documentale non autorizza firma, pubblicazione o attivazione commerciale.

## Prossimi passaggi, dopo P1

1. **CamperBoss#34**: verificare il retry AppLab dopo il guasto all'installazione di NDK; mantenere PR aperta fino a CI finale e richiesta esplicita di merge secondo `AGENTS.md`.
2. **24 manifest acquisiti**: `source_main_sha`, Git `manifest_blob_sha`, 100 controlli per app e generatore Store Operations già riconciliati. Nessun PASS indipendente, Store/Play o certificazione fisica dedotti dal documento.
3. **Cinque staging su main**: preservare `STAGING.json`, `staging_blob_sha`, `staging_source_sha`, stato e assenza di release Kit Android; implementazione e approvazione del prodotto sono blocchi separati.
4. Per eventuali app future, acquisire il Release Kit solo dopo merge su main con prove immutabili, eseguire CI esatta e preservare Hold World Days e l'unicità del repository FrameLab.
5. Le dichiarazioni legali, fiscali, merchant/trader, target audience e la pubblicazione Play restano responsabilità del titolare e necessitano evidenze esterne.

Controlli: `python3 scripts/check_play_portfolio.py`, `python3 -m unittest discover -s tests/store_readiness -v`. **Document integrity ≠ Store readiness.**

## Acquisizione storica snapshot 21 app — 09/12/2026

Le 11 Release Kit già su main sono ora `MAIN_MANIFEST_IN_APPLAB_SNAPSHOT`: l'inventario dettagliato conserva lo stesso `source_sha` e `manifest_blob_sha`. L'identità dei documenti non prova QA, privacy, firme, Play o status di release. Restano 5 PR Release Kit non acquisite e 5 progetti di staging. Zero certificazioni indipendenti. Il blocco World Days è invariato.

## Reconciliation P1 — 25 app con Release Kit acquisito (storico 09/12/2026)

Integrazioni su main e snapshot immutabili: Notification-Control#38, Phone-Guard#15, Adaptive-Landscape-Android#43, GalleryDrift#26. `MAIN_MANIFEST_IN_APPLAB_SNAPSHOT` = 15; `ON_MAIN_DECLARATION` = 10. Totale 25 app in dashboard, 2.500 controlli, zero PASS indipendenti.

CamperBoss#34 rimane `OPEN_PR_NOT_ON_MAIN` fino a verifica completa CI e merge espressamente consentito dal proprio `AGENTS.md`. Il primo AppLab gate è fallito scaricando/installando Android NDK: errore ZIP di `sdkmanager`, non difetto Dart provato; retry avviato separatamente.

Cozy Game, Magnetometro, Gitiasei, desktop-tutorial e Neon Arcade Runner risultano ora `STAGING_ON_MAIN`, con SHA di main e Git blob del file `STAGING.json`. Le dichiarazioni di origine `staging_source_sha` possono precedere il commit di merge, e NON sono artefatti firmati. Nessun package ID Android inventato. Si mantiene il blocco pubblicazione World Days; la collisione storica FrameLab è stata rimossa dal portfolio attivo nella riconciliazione P2.

## Riconciliazione P2 — 24 app attive (10/12/2026)

Una sola app FrameLab: `FrameLab-Google-AI-Studio` (source `440a643def7858e609a9b20747bada10908f00ba`). Il repository `app-fotografia` risultava non reperibile all'indirizzo GitHub registrato; non si deduce da questo alcuna modifica al package o alla firma di release.

I merged source SHA per `PDF-Unifier` (#5) e `Notification-Control` (#39) sono acquisiti con gli SHA dei **manifest effettivi su main**. Snapshot Play: **24 × 100 = 2.400** controlli, **24 × 14 = 336** gate, **64** riferimenti Git a documenti per **52** file distinti, **zero PASS indipendenti**. Portfolio: **30** app/prototipi e **14** repository infrastrutturali. Lo staging di cinque prototipi non è una release Android. World Days resta in HOLD.
