# PDF burocratico Play Store — recepimento tecnico 09/12/2026

Fonte di lavoro: «Checklist burocratica Google Play Store — 10 app Android»,
edizione 09/12/2026, sezioni 1-12, schede 01-10 e gate finale GO/NO-GO.
Questo file documenta solo modifiche realmente effettuate e non attribuisce certificazioni.

## Operazioni già integrate
- PR AppLab #249: Release Kit v1 integrato, 10 manifest/snapshot con 100 controlli ciascuno, 0 certificazioni.
- PR AppLab #250: generazione fascicoli separati per engineering, collaudo fisico e titolare/Play Console;
  hold World Days conservato come campo esplicito, non in testo libero.
- PR Art Drift #140: inventario Data Safety e bozza scheda IT/EN; docs linkate senza promozione dei gate.
- PR Cooking Anime #102: inventario Data Safety e bozza scheda IT/EN; docs linkate senza promozione dei gate.
- Questa PR: snapshot post-merge e hash Git esatti per Art Drift/Cooking Anime, senza stati PASS.

## Gate documentali non completati, rilevati dal PDF
- Sezioni 1-2: identità pubblica, indirizzo/contatti, profilo pagamenti, trader status, fiscalità italiana: TU/PRO.
- Sezioni 3-5: App Content, Privacy Policy HTTPS pubblicata, Data Safety nel portale, rating IARC e dichiarazioni: ancora da verificare.
- Sezioni 6-7: AdMob/UMP e acquisti solo dove integrati, e da provare su release esatta.
- Sezione 8: merged manifest / targetSdk, FGS, accesso archivi, GPS di background e permessi effettivi: non certificati da manifest JSON.
- Sezioni 9-10: asset screenshot della build finale, AAB e SHA, accettazione fisica su device, test Play.
- Sezioni 11-12: invio, rollout e manutenzione richiedono approvazione del titolare.
- World Days: pubblicazione/signing/testing sospesi per ordine del proprietario, invariati.

## Riscontro per la preparazione
| App | Compito tecnico specifico prioritario (non provato) |
| --- | --- |
| Battery Guard | Verifica FGS batteria, Billing e Ads/UMP; QA OEM Samsung/Xiaomi |
| Android Omni Cleaner | All-files/READ_MEDIA, eliminazione consapevole, ads non coercitivi |
| Anna's Diary | Dati privati, cancellazione account e backend, privacy dello spazio condiviso |
| Art Drift | Diritti effettivi opere + museo API, privacy URL, QA wallpaper |
| World Days | Fonti/editoriale e notifiche, senza sbloccare release HOLD |
| Cooking Anime | Diritti ricette/immagini, allergeni/traduzioni, privacy URL |
| TrailPath | Localizzazione in background, FGS GPS e autorizzazioni |
| Rotate 180° | Privacy URL esistente da verificare, overlay/accessibilità/FGS |
| Send to PC | Consolidare QA 1.28.x, TLS/LAN e AdMob; MAIN 1.27.3 |
| TasteAI | Privacy account/cloud, acquisti e natura effettiva delle feature AI |

## Tracciamento
Prima di aggiornare un controllo è necessaria un'evidenza verificabile sulla stessa build:
URL ufficiale, merged manifest, run GitHub, artifact SHA, prova device, screenshot Play
o certificazione indipendente dove prevista. Evitare di attribuire PASS a dichiarazioni.

## Consuntivo PDF — PR integrate e nuove evidenze sorgente

Sono state integrate con CI esatta e review senza finding bloccanti le seguenti PR:
- **Battery_Guard #21**: `main@9a1ca62cd27d9f5567bb9da7b1821a54f1383d50`; stato Store ancora NOT_VERIFIED.
- **Android-Omni-Cleaner #97**: `main@697972517d63e5e47e6010007855fa2c189ebee8`; stato Store ancora NOT_VERIFIED.
- **Agenda-per-Anna #381**: `main@4194babc9aa0d331ec7d09fb2f178764d6871b78`; stato Store ancora NOT_VERIFIED.
- **World-Days #280**: `main@c96cc963f1e1e339bc1fb6012bc16ee10d9919e0`; stato Store ancora NOT_VERIFIED.
- **180FlipCharge #24**: `main@5e16ca86e725633a2724d378a1d2616cf91363ea`; stato Store ancora NOT_VERIFIED.
- **Send-to-pc #73**: `main@0b9f9d5fb03328edb2d06be56d49694d7fb2054f`; stato Store ancora NOT_VERIFIED.
- **TasteAI #14**: `main@ec13b57690da53fb6d2b192a14b90af2dd5de021`; stato Store ancora NOT_VERIFIED.

- **Art Drift #140** e **Cooking Anime #102**: dossier Data Safety e listing IT/EN già acquisiti in AppLab #251.
- **AppLab #250**: workflow per 10 fascicoli Play pronto, solo preparatorio.
- **TrailPath #46**: al momento di questo aggiornamento NON integrata, E2E in corso; conserva il suo main precedente.
- Ogni app mantiene il proprio manifest e l'esatta identità Git blob; nessun controllo Store diventa PASS per un semplice merge.
- La sospensione World Days è ora anche un gate di validazione negli ambienti di release manuali, oltre al campo `release_hold=true` AppLab.
