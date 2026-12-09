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
Rotate 180°, Send to PC e TasteAI sono inclusi con manifest esatti e stati dichiarati non promossi a PASS.\n\nLe altre app sono presenti nell'inventario come onboarding se manca il manifest. Nessuna scrittura o adozione automatica nei loro repository. Al prossimo step identificare permessi/funzioni, adottare il manifest del Release Kit e raccogliere prove con AppLab, senza simulare stati. Ciò non modifica i test automatici esistenti o la policy di Store.
