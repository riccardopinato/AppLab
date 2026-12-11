# P2 — Secondo lotto: triage tecnico 24 applicazioni

**Stato: source-only; nessun gate Play certificato o chiuso.**
La fonte corrente è `integration/store-readiness/apps.json` più il registro
`p2/source_document_probes.json`, riconciliati da `p2_closure.py`.

## Riproduzione

```bash
python3 scripts/p2_technical_triage.py --json build/store-ops/P2_TECHNICAL_BATCH2.json
python3 -m unittest discover -s tests/store_readiness -v
```

L'output copre tutte le **24 app**, i **336 gate** complessivi, e **192 slot**
(8 classi tecniche per app). Le 24 bozze Store e i soli 3 riferimenti
sorgente `privacy_in_app` sono evidenze di **presenza nel repository**, non
di effettiva accessibilità runtime. Le 21 assenze nel registro NON provano che
la UI privacy non esista nel codice.

## Priorità dei controlli tecnici

| Repository | Rischio da verificare | Prove non ancora acquisite |
|---|---|---|
| ArtDrift-Infinite-Art-Gallery | Bitmap e canvas con miniature offline | Profilo memoria P90, manifest consolidato, DEX pacchetto |
| GalleryDrift | MediaStore e permessi foto, bitmap locali | Runtime permessi limitati/rifiutati, P90, DEX |
| FrameLab-Google-AI-Studio | Rendering immagini, target SDK generato, firma release | Target su AAB esatto, P90, DEX, certificato non-debug |

**Verifiche sorgente mirate:** Art Drift genera il manifest tramite
`scripts/patch_android.py` (INTERNET, SET_WALLPAPER); Gallery Drift lo
genera con `scripts/patch_android.py` (READ_MEDIA_IMAGES,
READ_MEDIA_VISUAL_USER_SELECTED e READ_EXTERNAL_STORAGE limitato ad API 32).
Sono input per l'inventario dei permessi, non il merged manifest della build.
FrameLab descrive il percorso di firma fail-closed in
`release-kit/ANDROID_RELEASE_GAPS.md`, ma lascia il target numerico al
Flutter SDK: serve leggerlo sull'artefatto finale.

## Corsie indipendenti

- **CODE_DOCS:** verifica source SHA corrente, inventario SDK e manifest unificato,
  presenza link privacy UI, metadati build, analisi DEX solo su APK/AAB esatto;
  produrre prove per repository, senza autoapprovazione.
- **DEVICE / SIGNED_ARTIFACT:** P90 memoria RSS anonima+swap, bitmap, test hardware,
  firma e hash AAB. Non sostituibili dalla CI documentale.
- **OWNER_LEGAL / PLAY_CONSOLE:** informativa pubblica approvata, Data Safety,
  supporto, dichiarazioni, testing, autorizzazione esplicita alla pubblicazione.

**World Days rimane in HOLD.** FrameLab è rappresentato da un solo repository.
Il triage non muta manifest di release, non avvia build, non firma, non carica
su Play e non assegna alcun PASS indipendente.

I 192 slot sono una *worklist tecnica*, non 192 test eseguiti. Per chiudere un
gate servono le evidenze reali definite in `scripts/p2_closure.py`.

## Risultati CI source-only — 11/12/2026

Registro machine-readable: [BATCH2_ANDROID_CI_EVIDENCE_20261211.json](BATCH2_ANDROID_CI_EVIDENCE_20261211.json).
Queste sono **prove eseguite su revisioni di merge sintetiche delle PR**:
non equivalgono a verifiche dei commit `main` risultanti dal merge,
né a evidenze di un AAB commerciale firmato.

| App | PR | CI Android | DEX locali non compressi | Report GitHub | Integrazione |
|---|---|---|---:|---|---|
| Art Drift | #142 | SUCCESS | 871.868 byte | artifact 16510344963 | MERGED |
| Gallery Drift | #29 | SUCCESS | 2.466.648 byte | artifact 16510708055 | MERGED |
| FrameLab | #14 | SUCCESS dopo fix icona mancante | non letto dall'archivio report | artifact 16510994706 | MERGED |

Art Drift e Gallery Drift hanno inoltre gli APK interni archiviati come artifact
16510238280 e 16511167743. FrameLab ha prodotto l'APK interno in CI,
ma non un artifact APK separato: è stato archiviato soltanto il report.
FrameLab #14 è stata successivamente portata fuori da Draft e integrata
su `main` (`2974123fb5b6526f1a7c0154a4bdb7fb0cf0d72c`),
con CI della PR completata con successo. La precedente difficoltà del
connettore GitHub è risolta.

I valori DEX sono suggerimenti quantitativi locali derivati dai log CI;
non sono percentuali R8/DEX di Play Bundle Explorer. Mancano ancora prove
memoria P90 Android vitals, test hardware, privacy pubblica approvata,
firma AAB commerciale e approvazioni Play Console. **Zero gate Store promossi.**
