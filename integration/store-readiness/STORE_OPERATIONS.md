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
