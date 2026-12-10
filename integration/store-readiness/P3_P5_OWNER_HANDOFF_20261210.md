# App Factory — P3/P4/P5: registro operativo Play per 24 app

**Aggiornamento:** 10/12/2026. **Autorità:** SOURCE_ONLY_OWNER_HANDOFF. **Snapshot AppLab:** `27db1dcaa9671d4a0c086f5530237121a9868ff2`. Non è un audit legale, un test su dispositivo, una release candidata certificata o una dichiarazione inviata a Play Console. Lo snapshot va riconciliato dopo ogni merge nei repository sorgenti. I riferimenti Git e i flag dei manifest descrivono soltanto i file osservati.

## Obiettivi e responsabilità

- **P3 — Privacy/Data Safety:** CODE_DOCS raccoglie SDK, permessi, dati locali/remoti, retention, privacy in-app e draft legale specifico per app. OWNER_LEGAL verifica e approva; PLAY_CONSOLE registra soltanto dichiarazioni comprovate. Nessuna risposta precompilata con assunzioni "non raccoglie dati".
- **P4 — Release candidate e device QA:** verificare targetSdk nel **bundle effettivo**, eventuali ABI/native 16KB, merged manifest, signing upload key, versione monotona, SHA-256 AAB, installazione, upgrade conservativo, OEM/Doze e test funzionali su dispositivi reali. CI/debug APK non sostituisce questa prova.
- **P5 — Play Console:** contatto sviluppatore e sito verificabili, trader/merchant e fiscalità, app access, target audience/età, classificazione IARC, prezzi/paesi, screenshot originali, licenze e review, Privacy Policy HTTPS, modulo Data Safety e eventuali dichiarazioni Ads, Billing, FGS. Ogni app necessita approvazione esplicita di pubblicazione.

## Stato delle 24 app — prima prova tecnica e azione dell'owner

| App / repository | Target SDK letto **da sorgente** | Priorità tecnica specifica (P3–P4) | Decisione / prova esterna (P5) |
|---|---|---|---|
| [Battery Guard](https://github.com/riccardopinato/Battery_Guard) | 36 (Gradle) | FGS batteria/Ads/UMP/Billing e firma persistente; QA Samsung e Xiaomi | Confermare Ads/UMP, prodotti Billing, dichiarazioni FGS e contatti |
| [Android Omni Cleaner](https://github.com/riccardopinato/Android-Omni-Cleaner) | 36 (Gradle) | Ads interstitial/banner, accessi file/permessi, Play Billing e release monetizzata | Confermare prezzo/Ads, Data Safety SDK e raccolta file |
| [Anna's Diary](https://github.com/riccardopinato/Agenda-per-Anna) | Android generato: da provare | Account, cloud, dati condivisi e backup: cancellazione e upgrade in-place | Approvare account deletion in-app/web, policy sync e premium |
| [Art Drift](https://github.com/riccardopinato/ArtDrift-Infinite-Art-Gallery) | Android generato: da provare | Licenze immagini/opere, asset e wallpaper/canvas su device | Confermare diritti d'autore, attribuzioni e screenshot |
| [World Days](https://github.com/riccardopinato/World-Days) | Android generato: da provare | OWNER_HOLD: nessuna firma, QA finalizzata alla pubblicazione o invio Play | Mantenere sospensione finché non arriva un nuovo consenso esplicito |
| [Cooking Anime](https://github.com/riccardopinato/CookingAnime) | Android generato: da provare | Licenze immagini anime/ricette, correttezza dati e privacy | Approvare uso commerciale di asset e scheda Store |
| [TrailPath](https://github.com/riccardopinato/TrailPath) | Flutter targetSdk dinamico: da provare | GPS, posizione precisa, routing online, FGS location, offline/GPX | Confermare disclosure posizione e scopi FGS; test in campo |
| [Rotate 180°](https://github.com/riccardopinato/180FlipCharge) | 36 (Gradle) | FGS e rotazione/sensori, permission flows, firmware e backup | Confermare dichiarazioni FGS, privacy e assenza claim OEM |
| [Send to PC](https://github.com/riccardopinato/Send-to-pc) | 36 (Gradle) | TLS/trasferimento file, Ads/UMP, firma storica; main non coincide con QA firmata 1.28.4 | Approvare supporto, trasferimenti dati e modello Ads |
| [TasteAI](https://github.com/riccardopinato/TasteAI) | Flutter targetSdk dinamico: da provare | Login, cloud, AI, preferenze/ricette: trattamento dati e Billing | Decidere provider/consensi account, prezzi e Data Safety |
| [FrameLab](https://github.com/riccardopinato/FrameLab-Google-AI-Studio) | Flutter targetSdk dinamico: da provare | Release usa firma debug in sorgente; diritti contenuti catalogo; niente IA foto runtime | Confermare firma permanente, marchio e claim editoriali |
| [PDF Unifier](https://github.com/riccardopinato/PDF-Unifier) | 36 (Gradle) | Documenti PDF, SDK Firebase AI/AppCheck/Ads, accesso storage e firma | Confermare trasferimenti esterni, pubblicità e politica dei file |
| [Tabletop Motion Alarm](https://github.com/riccardopinato/Tabletop-Motion-Alarm) | 37 (Gradle) | FGS specialUse, sensori/CAMERA; README versionCode 4 vs Gradle 5 | App paid upfront: prezzo, FGS/video e permessi reali |
| [FocuSense](https://github.com/riccardopinato/FocuSense) | 36 (Gradle) | RECORD_AUDIO solo livello dBFS dichiarato, FGS microphone, Ads/UMP, Billing | Confermare provider Ads, prodotto lifetime e consenso sensori |
| [Pockara / Pocket Guard](https://github.com/riccardopinato/Pocket-Guard) | 36 (Gradle) | PRELAUNCH_PRO_PREVIEW=true, FGS specialUse e PIN/biometria | Rimuovere bypass di QA prima di Play; prodotti Billing e FGS |
| [CashMate AI](https://github.com/riccardopinato/CashMateAI) | 36 (Gradle) | Room v6 e migrazione legacy non certificata; cloud/AI sospesi; firma storica | Account deletion/retention se si abilita OAuth, privacy finanziaria |
| [GenitoriAI / ParentsAI](https://github.com/riccardopinato/ParentsAI) | 36 (Gradle) | Dati di minori, immagini, Gemini/Firebase; assistente non medico | Target genitori/caregiver, privacy minori, base giuridica, età |
| [Corpo Umano](https://github.com/riccardopinato/App-corpo-umano) | Android generato: da provare | App educativa con SVG e contenuti di anatomia; mismatch versioni README/pubspec | Contenuti e licenze, eventuale dichiarazione Health apps |
| [Notes Ecosistema](https://github.com/riccardopinato/Notes-Ecosistema) | Android generato: da provare | Private notes, GitHub sync, local AI pack e migrazione Kotlin/Flutter | Token/cloud, cancellazione e modello Plus non ancora commercializzato |
| [Wonderlog](https://github.com/riccardopinato/Wonderlog) | Android generato: da provare | Viaggi/foto/GPS, Supabase/RLS, RevenueCat, migrazione Room→Drift | Sync/delete account e condivisioni Anna's Diary, monetizzazione |
| [Notification Control](https://github.com/riccardopinato/Notification-Control) | 36 (Gradle) | NotificationListener/terze parti, media SAF, optional Google ID, Billing | Dati sensibili, accessibilità privacy e permessi Play |
| [Phone Guard](https://github.com/riccardopinato/Phone-Guard) | 37 (Gradle) | FGS e localizzazione anti-smarrimento; controlli permission/OEM | Dichiarazioni servizi/posizione, stabilità firma e supporto |
| [Adaptive Landscape (Deskland)](https://github.com/riccardopinato/Adaptive-Landscape-Android) | Android generato: da provare | Wallpaper dinamici e progetto Flutter generato; integrazione desktop vs Android | Licenze asset, package/signing e screenshot Android autentici |
| [Gallery Drift](https://github.com/riccardopinato/GalleryDrift) | Android generato: da provare | Lettura foto/cartelle locali, cancellazione selettiva e permessi media | Confermare scope Photo Picker/SAF, backup e privacy di galleria |

**Conteggio verifiche SDK source-only:** 10 repository con `targetSdk=36` espresso nel Gradle, 2 con `targetSdk=37`, 3 con `targetSdk=flutter.targetSdkVersion` (non numerico in quel file), 9 con configurazione Android generata/scaffold da verificare. **Nessuno** equivale alla verifica del targetSdk nel bundle destinato a Google Play.

## Modello di raccolta evidenze per ogni app

| Responsabile | Evidenza da fornire | Stato iniziale |
|---|---|---|
| CODE_DOCS | PR con listing IT/EN verificato, matrice dati/SDK e analisi manifest/package | Da integrare e verificare |
| DEVICE | Android reale, modello, versione OS, scenari, screenshot, crash log e artifact SHA | NOT_VERIFIED |
| SIGNED_ARTIFACT | AAB SHA-256, source SHA, signing certificate, versionCode, build once | NOT_VERIFIED |
| OWNER_LEGAL | Privacy policy per app, trattamento dati/SDK, età, prezzi, contatto, titolarità e diritti asset | NON APPROVATO |
| PLAY_CONSOLE | Data Safety, App Content, package, firma, test track e release authorization | NON ESEGUITO |

## Verifiche Google Play da parte del titolare

1. Stabilire per ogni app **gratuita/a pagamento**, prezzo, paesi, lingue, target audience e categoria; verificare identità, trader/merchant e contatto pubblico.
2. Pubblicare una Privacy Policy HTTPS per ciascuna app e renderla raggiungibile nell'app; confrontare i flussi effettivi con il questionario Data Safety.
3. Se l'app consente **creazione account**, verificare cancellazione account e dati nell'app e tramite route web esterna, retention e backend; niente risposte di facciata.
4. Per **Ads/UMP**, **Billing** e **FGS**, dichiarare solo le funzionalità effettive del bundle finale e fornire consensi, transazioni/test e video/giustificazioni dove richiesti.
5. Produrre screenshot veri dal candidate, icona 512×512 e feature graphic 1024×500 con licenze; verificare versionCode/package e firme.
6. Se soggetto al requisito di closed testing per account personali creati dopo il 13/11/2023: almeno **12 tester opt-in per 14 giorni consecutivi** prima della richiesta di accesso production. Applicabilità da verificare in Console.
7. Solo dopo l'accettazione di tutte le prove: richiesta esplicita del titolare per upload AAB in Internal Testing, test closed/open ove dovuto, ed eventuale successiva produzione.

## Policy ufficiali da ricontrollare prima della submission

- Target SDK: https://support.google.com/googleplay/android-developer/answer/11926878
- Dati utenti e privacy policy: https://support.google.com/googleplay/android-developer/answer/10144311
- Cancellazione account: https://support.google.com/googleplay/android-developer/answer/13327111
- Requisiti closed testing: https://support.google.com/googleplay/android-developer/answer/14151465
- Test interno/chiuso: https://support.google.com/googleplay/android-developer/answer/9845334

**World Days rimane in OWNER_HOLD**: nessun percorso di firma, device QA finalizzato allo Store, upload o pubblicazione in assenza di nuova autorizzazione esplicita. Le cinque app con solo staging restano fuori dalle 24 release-candidate Android; CamperBoss #34 resta PR non integrata, da gestire separatamente secondo `AGENTS.md` del repository.

**Conclusione operativa:** 24 × 14 = 336 gate e 24 × 100 = 2.400 controlli documentali, zero PASS indipendenti, zero certificazioni Store. Questo registro non modifica alcuno stato di Release Kit.
