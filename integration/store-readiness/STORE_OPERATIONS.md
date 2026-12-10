# Store Operations — fascicoli Google Play (solo preparazione)

Generatore deterministico dai **25 snapshot SHA-pinned** del Release Kit presenti in AppLab.
Divide il lavoro per ciascuna app in **codice/documenti**, **collaudo fisico** e
**account/Play Console**. Le attività del titolare sono scelte/dichiarazioni,
non passaggi delegati silenziosamente a un agente.

```bash
python3 scripts/store_operations.py \
  --json build/store-ops/play-handoff.json \
  --markdown build/store-ops/PLAY_HANDOFF.md
python3 -m unittest discover -s tests/store_readiness -v
```

Si può scaricare un fascicolo aggiornato (rispetto agli snapshot committati)
dagli artifact del workflow **Store Operations Handoff (advisory only)**.

**ATTENZIONE:** gli snapshot non sono live e potrebbero non corrispondere al
`main` attuale delle singole app. Prima di procedere con una release bisogna
aggiornare il Release Kit dell'app, il suo source SHA, il Git blob snapshot e
la proiezione Store Readiness. Gli URL e i PASS dichiarati non certificano la
realtà esterna. Non vengono creati keystore, AAB, ads, acquisti, richieste
Play Console, né si inviano o pubblicano dati.

Il blocco di pubblicazione World Days rimane operativo.

## P2 — worklist di chiusura source-only (10/12/2026)

La nuova ricognizione ha verificato **61 file** presso i commit sorgente immutabili delle 25 app: **25 inventari dati, 25 checklist di release, 9 bozze listing Store e 2 file UI privacy**. La coppia percorso/bloc Git si trova in `integration/store-readiness/p2/source_document_probes.json`. Tutti i 25 branch `main` erano coincidenti con gli SHA registrati alla verifica del 10/12/2026: fotografia storica, non controllo continuo.

**Limite probatorio:** un blob Git prova soltanto che il documento era presente e ne identifica i byte. Non verifica qualità del testo, conformità privacy, accesso dentro l'app, pubblicazione HTTPS, Data Safety, merged manifest o AAB, dispositivi reali, account e Play Console.

Eseguire in aggiunta al generatore già esistente:

```bash
python3 scripts/p2_closure.py \
  --json build/store-ops/P2_CLOSURE_REGISTER.json \
  --per-app-dir build/store-ops/p2/app-dossiers
python3 -m unittest discover -s tests/store_readiness -v
```

L'artefatto CI include **25 fascicoli separati** e un registro machine-readable con **14 gate per app (350 azioni)**. I gate applicabili restano `OPEN_REQUIRES_INDEPENDENT_EVIDENCE`; gli N/A sono solo `DECLARED_NA_NOT_EXTERNALLY_VERIFIED`. I 100 controlli per app restano distinti nella dashboard (2.500 controlli, zero PASS indipendenti).

Ogni gate indica esattamente i soggetti che devono produrre evidenza: `CODE_DOCS` (PR e documenti sorgente), `DEVICE` (telefono reale + risultati), `OWNER_LEGAL` (approvazioni legali, privacy, responsabilità commerciale), `PLAY_CONSOLE` (dichiarazioni e accessi esterni), `SIGNED_ARTIFACT` (AAB/firmatura e SHA). Nessuna attività esterna è attestata dall'agente. L'account deletion rimane da verificare sulle app con account; Ads/UMP, Billing e FGS sono condizionali alla realtà della build finale, non ai soli flag.

### Fonti Google Play verificate il 10/12/2026

- Requisito target API 36 per le nuove app/aggiornamenti Android smartphone da agosto 2026, con eccezioni specifiche: https://support.google.com/googleplay/android-developer/answer/11926878
- Informativa privacy e Data Safety, inclusi SDK terzi: https://support.google.com/googleplay/android-developer/answer/10144311
- Cancellazione account e collegamento web, ove dovuti: https://support.google.com/googleplay/android-developer/answer/13327111
- Per determinati account sviluppatore personali aperti dopo il 13/11/2023: almeno 12 tester opt-in per 14 giorni consecutivi: https://support.google.com/googleplay/android-developer/answer/14151465
- Contenuti, accesso app, fascia d'età e permessi a rischio in Play Console: https://support.google.com/googleplay/android-developer/answer/9859455

Resta imposto **World Days HOLD**: nessuna firma, QA fisica finalizzata alla pubblicazione o invio Play. La collisione del package `com.framelab.framelab` tra i due FrameLab resta un blocco. Nessun artifact P2 concede Store release authority.
