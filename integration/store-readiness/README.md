# AppLab — Store Readiness advisory MVP
Stato: CANDIDATE. La dashboard `/store-readiness/` è uno **snapshot statico** e non un monitoraggio live. Non emette certificazione, GO/NO-GO automatico né upload Play.

## Autorità
Factory Core catalogo `release-kit/v1/store-readiness/controls.json`, Release Kit v1 per dichiarazioni, AppLab `release_assurance.py` per trusted runtime/certification, release gate per-app e prove della Console. **Mai** promuovere `gates.*.status=PASS` dichiarato a PASS indipendente.

## Rigenerazione
Con checkout di App-Factory-Core e AppLab:
```bash
python3 scripts/store_readiness.py \
  --catalog ../App-Factory-Core/release-kit/v1/store-readiness/controls.json \
  --apps integration/store-readiness/apps.json \
  --output frontend/public/store-readiness/reports.json
python3 -m unittest discover -s tests/store_readiness -v
cd frontend && npm ci && npm run build
```

Per ogni snapshot, fissare `source_sha` da GitHub e `manifest_blob_sha` del file reale. Il generatore verifica il Git blob, la corrispondenza repo, gli stati e 100 ID. Questa è **integrità del documento**, non validazione semantica dei dati, test di dispositivo o firma della release. Applicazioni senza manifest restano ONBOARDING_PENDING senza dati inventati.

## Pilota Battery Guard
Repo `riccardopinato/Battery_Guard`, source `86666e9678ecd2765283d263f05b0190b3b9afb1`. I 14 gate del manifest sono 13 NOT_VERIFIED e 1 NOT_APPLICABLE (account deletion dichiarata con accounts=false). Blocchi ulteriori documentati in RELEASE_GATE.md: backend Billing, firma produzione, prova fisica Samsung/Xiaomi, FGS specialUse, Ads/UMP e Console. Nessuna evidenza fisica/Play acquisita in questo MVP. La separazione `release_assurance.py` resta intatta.

## Espansione
Rotate 180°, Send to PC e TasteAI sono inclusi con manifest esatti e stati dichiarati non promossi a PASS.\n\nIl lotto 09/12/2026 ha aggiunto Anna's Diary, Art Drift, World Days, Cooking Anime e TrailPath (manifest esatto sul main di ciascuna app). Inventario: **10/10 con snapshot**, nessun PASS indipendente, tutte le app NOT_STORE_READY. Send to PC usa il nuovo SHA postmerge della PR #72, con la v1.28.4 limitata al ramo signed-QA. I source SHA non sono una certificazione device/Store; World Days mantiene il blocco pubblicazione imposto dal proprietario. Ogni aggiornamento futuro dello stato richiede una nuova acquisizione esplicita e rigenerazione del report, non avviene in tempo reale.

## Fascicoli di preparazione Play Console

Vedi [Store Operations](STORE_OPERATIONS.md) per generare 24 handoff distinti con obblighi di codice, QA fisica e completamento manuale di Play Console. Il generatore è advisory, non firma né pubblica alcun AAB.

## Seconda ondata — 11 acquisizioni source-pinned (09/12/2026)

AppLab conserva ora i manifest esatti di **21 app**: i dieci storici più undici copie da commit `main` identificati per `source_sha` e `manifest_blob_sha`. `apps.json` è il registro completo, mentre `portfolio/apps.json` conserva separatamente i restanti progetti non pronti per l'inventario dettagliato. Sono **2.100 controlli**, 100 per app, senza PASS indipendenti; `EXACT_BLOB_MATCH` significa solo integrità del documento.

La collisione storica `com.framelab.framelab` fra i due FrameLab era registrata; `World-Days` mantiene l'owner HOLD. Nessuna autorizzazione alla firma, test fisico o Play. La visualizzazione è uno snapshot statico, non una certificazione.

## Terza ondata — 25 Release Kit su main (fotografia storica, 09/12/2026)

La dashboard contiene **25 app**, **2.500 controlli**, zero PASS indipendenti e zero certificazioni Store. Quattro nuovi snapshot sono acquisiti direttamente dai commit post-merge di Notification Control, Phone Guard, Adaptive Landscape e Gallery Drift; `apps.json` conserva `source_sha` e `manifest_blob_sha`. L'handoff operativo comprende gli stessi 25 fascicoli, senza invii a Google Play.

Resta `CamperBoss#34` aperta, in verifica dopo un errore temporaneo nell'installazione dell'NDK nel workflow AppLab. I cinque progetti staging sono ora su main, con `STAGING.json` verificato tramite Git blob; nessun Android `manifest.json` utilizzabile è stato trovato e non sono conteggiati nei 2.500 controlli.

`World-Days` conserva `release_hold=true`. Il doppione FrameLab viene rimosso nella riconciliazione successiva. Non dedurre né firma di produzione né privacy/legal/Play/dati dispositivi dalla presenza dei documenti.

## Stato corrente — 10/12/2026

**24 app**, **2.400 controlli**, **336 gate**, zero PASS indipendenti, zero certificazioni Store. Il singolo FrameLab attivo è `riccardopinato/FrameLab-Google-AI-Studio`: `app-fotografia` non è più reperibile al link GitHub precedentemente registrato. Gli aggiornamenti post-merge PDF Unifier #5 e Notification Control #39 sono pin al `main` corrente, con **64 riferimenti documentali / 52 file distinti** (solo presenza Git). Le fotografie a 21 e 25 app sopra sono ricostruzioni storiche. World Days rimane in HOLD; niente upload Play o certificazioni automatiche.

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

## Diagnosi della deriva dei pin

`scripts/store_source_drift.py` accetta osservazioni GitHub di sola lettura
(`GITHUB_HEAD_OBSERVATION_ONLY`). Per ogni repository il record può includere,
oltre a `head_sha`, il campo opzionale `manifest_blob_sha`: rilevare il Git
blob di `release-kit/manifest.json` risolvendo il tree dell'esatto `head_sha`,
non leggendo il branch mobile o il blob dello snapshot stesso. Omettere il
campo quando la lettura del blob non è verificabile.

`release_kit_manifest.state` è `SAME_BLOB`, `CHANGED_BLOB` o `NOT_COMPARED`.
Solo `SAME_BLOB` rende riutilizzabili i byte del manifest. Documenti
richiamati dal manifest, build, firme, verifiche runtime e Console non sono
coperti dal confronto. `exact_build_evidence_state` distingue sorgente
obsoleta (`STALE_SOURCE`), non osservata (`SOURCE_NOT_OBSERVED`) e
corrispondenza del solo SHA (`SOURCE_MATCH_ONLY`). Quest'ultima non certifica
alcun artefatto. Pin, gate di rilascio, HOLD ed exit code restano invariati;
anche con manifest uguale un pin obsoleto continua a produrre exit 2.
