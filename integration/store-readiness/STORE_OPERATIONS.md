# Store Operations — fascicoli Google Play (solo preparazione)

Generatore deterministico dai **24 snapshot SHA-pinned** del Release Kit presenti in AppLab.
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

## P2 — worklist di chiusura source-only (fotografia precedente, 10/12/2026)

La precedente ricognizione aveva verificato **65 riferimenti documentali (51 file distinti)** presso i commit sorgente immutabili delle 25 app: **25 inventari dati, 25 checklist di release, 12 bozze listing Store e 3 file UI privacy**. La coppia percorso/bloc Git si trova in `integration/store-readiness/p2/source_document_probes.json`. Tutti i 25 branch `main` erano coincidenti con gli SHA registrati alla verifica del 10/12/2026: fotografia storica, non controllo continuo.

**Limite probatorio:** un blob Git prova soltanto che il documento era presente e ne identifica i byte. Non verifica qualità del testo, conformità privacy, accesso dentro l'app, pubblicazione HTTPS, Data Safety, merged manifest o AAB, dispositivi reali, account e Play Console.

Eseguire in aggiunta al generatore già esistente:

```bash
python3 scripts/p2_closure.py \
  --json build/store-ops/P2_CLOSURE_REGISTER.json \
  --per-app-dir build/store-ops/p2/app-dossiers
python3 -m unittest discover -s tests/store_readiness -v
```

L'artefatto CI della fotografia precedente includeva **25 fascicoli separati** e un registro machine-readable con **14 gate per app (350 azioni)**. I gate applicabili restano `OPEN_REQUIRES_INDEPENDENT_EVIDENCE`; gli N/A sono solo `DECLARED_NA_NOT_EXTERNALLY_VERIFIED`. I 100 controlli per app restano distinti nella dashboard (2.500 controlli, zero PASS indipendenti).

Ogni gate indica esattamente i soggetti che devono produrre evidenza: `CODE_DOCS` (PR e documenti sorgente), `DEVICE` (telefono reale + risultati), `OWNER_LEGAL` (approvazioni legali, privacy, responsabilità commerciale), `PLAY_CONSOLE` (dichiarazioni e accessi esterni), `SIGNED_ARTIFACT` (AAB/firmatura e SHA). Nessuna attività esterna è attestata dall'agente. L'account deletion rimane da verificare sulle app con account; Ads/UMP, Billing e FGS sono condizionali alla realtà della build finale, non ai soli flag.

### Fonti Google Play verificate il 10/12/2026

- Requisito target API 36 per le nuove app/aggiornamenti Android smartphone da agosto 2026, con eccezioni specifiche: https://support.google.com/googleplay/android-developer/answer/11926878
- Informativa privacy e Data Safety, inclusi SDK terzi: https://support.google.com/googleplay/android-developer/answer/10144311
- Cancellazione account e collegamento web, ove dovuti: https://support.google.com/googleplay/android-developer/answer/13327111
- Per determinati account sviluppatore personali aperti dopo il 13/11/2023: almeno 12 tester opt-in per 14 giorni consecutivi: https://support.google.com/googleplay/android-developer/answer/14151465
- Contenuti, accesso app, fascia d'età e permessi a rischio in Play Console: https://support.google.com/googleplay/android-developer/answer/9859455

Resta imposto **World Days HOLD**: nessuna firma, QA fisica finalizzata alla pubblicazione o invio Play. La precedente collisione del package `com.framelab.framelab` è documentata qui come fatto storico; lo stato aggiornato è riportato sotto. Nessun artifact P2 concede Store release authority.

## P2 — aggiornamento source-pinned (10/12/2026)

Acquisiti i commit post-merge delle PR [GalleryDrift#27](https://github.com/riccardopinato/GalleryDrift/pull/27) e [Phone-Guard#16](https://github.com/riccardopinato/Phone-Guard/pull/16), con Git blob manifest esatto. I documenti sorgente distinti verificati come **presenza file** salgono a **65 riferimenti** (51 file distinti; 25 inventari, 25 checklist, 12 bozze listing, 3 riferimenti UI privacy). Le attività di approvazione, QA e Play restano aperte; i 2.500 controlli restano senza PASS indipendenti. La scheda Store resta una bozza non approvata. Il registro conserva l'attuale fotografia degli altri 22 repository, senza inventare promozioni o automatismi.

### P2 — Adaptive Landscape #44 integrata (10/12/2026)

Sincronizzato `Adaptive-Landscape-Android@3ac3cf5d6f90e0af37686519c12eb6839b199c40` con blob manifest `603912403c1af3688c45b53abbacd0cc221f458d`. La nuova bozza Store IT/EN (`release-kit/PLAY_LISTING_DRAFT.md`) è rilevata come **FILE_PRESENT_AT_SOURCE_SHA_ONLY**; l'inventario `release-kit/PLAY_PREPARATION.md` è stato aggiornato. Nessun gate legale, fisico, di firma o Play è stato promosso. Le PR non integrate restano escluse dai riferimenti main.

### P2 — PDF Unifier, Notification Control e consolidamento FrameLab (10/12/2026)

**Stato corrente:** **24 app Android**, **336 gate**, **2.400 controlli**, zero PASS indipendenti e zero certificazioni Store. Presenza documentale SHA-pinned: **64 riferimenti** (**52 file distinti**) suddivisi in **24 inventari dati**, **24 checklist release**, **13 bozze Store listing** e **3 riferimenti UI privacy**. Le sezioni precedenti conservano la fotografia storica a 25 app.

Fonte unica FrameLab: `riccardopinato/FrameLab-Google-AI-Studio@440a643def7858e609a9b20747bada10908f00ba`, package `com.framelab.framelab`. Il precedente repository `riccardopinato/app-fotografia` ha restituito GitHub 404 ed è escluso dal portfolio attivo. **Nessun cambio del package**, nessuna attestazione sulla firma/distribuzione precedente né sullo stato Play Console.

PDF Unifier: PR #5 integrata, `riccardopinato/PDF-Unifier@270b023b7a5e98b60d2bab0518891ea4f5653ea9`, manifest `7e23a6f7e15418de669b49596ff85fb9da63e53a`. Bozza listing IT/EN source-only.

Notification Control: PR #39 integrata, `riccardopinato/Notification-Control@ce9dd3e25d8d2cc63132b0dac1f27b41eae966cb`, manifest `148a8dedfcaf25e08a5ce7a6382a0a9b0efa8c42`. Matrice Data Safety source-only, **non** dichiarazione inviata alla Console.

**Limiti:** World Days rimane `OWNER_HOLD`. Privacy pubblica, Data Safety, supporto, firma reale, dispositivo, account e Play Console restano `NOT_VERIFIED` dove applicabili. La fonte principale FrameLab non è certificata alla pubblicazione solo perché unica.

### P2 — riconciliazione post-merge 10 app (10/12/2026)

I documenti IT/EN e gli inventari Data Safety fonte-only di dieci app sono ora integrati nei relativi `main` e riferiti a SHA immutabili: FrameLab, Tabletop Motion Alarm, FocuSense, Pockara, CashMate AI, GenitoriAI, Corpo Umano, Notes Ecosistema, Wonderlog e TrailPath. **24 app**, **336 gate**, **2.400 controlli**, **74 riferimenti Git** a **71 file distinti** (24 inventari, 24 checklist, 23 Store listing, 3 riferimenti UI privacy); **zero PASS indipendenti**. `Notification-Control#40` rimane esclusa dal resync finché i test trusted runtime non sono completati. La presenza dei documenti non è approvazione legale, QA, AAB, firma o Play Console.

### P2 — Notification Control #40 (10/12/2026)

La PR Notification Control #40 è integrata e il nuovo source SHA è `9c5d70f51ed49af440509612bb57e3a856780466`, con manifest Git blob `4527cbed96470166554c3f263887043a9155b7d4`. Registrata la nuova bozza Store IT/EN. **24/24 dossier con Store listing su main**, **75 riferimenti documentali / 72 file distinti**, **336 gate / 2.400 controlli**, zero PASS indipendenti, zero certificazioni Play. La build AppLab e la verifica trusted della PR documentale sono completate ma non costituiscono QA fisica, firma AAB commerciale, approvazione legale o pubblicazione.

## Google Play 2027 — policy memoria e DEX (Factory 0e05783c15be)

AppLab importa il catalogo centrale aggiornato (Core Git blob
`706bef207787f46a7db1b2cc0d5768aad321744c`) nei **100 ID stabili**, senza creare un altro manifest
o inventare nuovi PASS. PER-03: P90 RAM anon RSS+swap e bitmap per fascia RAM,
app state e metrica osservati in Android vitals. PER-08: dimensione DEX e
percentuali disponibili di ottimizzazione, riduzione e offuscamento in App
bundle explorer, se applicabili.

Scadenza policy: **15 febbraio 2027**. Core aggiunge un preflight opzionale
su APK/AAB (nessuna build implicita) in
`release-kit/v1/product-quality-2027/inspect_artifact.py`: la somma
delle dimensioni DEX e solo un indicatore locale, NON verifica Play.

Nessuna app diventa STORE_READY, zero verifiche Play Console P90/DEX nuove.
Per i prossimi test, dare priorita alle gallerie/canvas (Art Drift,
Gallery Drift, FrameLab) per rischio bitmap, poi alle app con molte
dipendenze DEX. Non avviare 24 build o emulazioni senza motivo.
Policy: https://support.google.com/googleplay/android-developer/answer/18852573
