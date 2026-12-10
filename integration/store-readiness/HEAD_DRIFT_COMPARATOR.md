# Controllo anti-drift dei dossier Play — solo sorgente

Aggiunta per l'ondata B della App Factory, senza duplicare la riconciliazione delle 24 app già presente nella PR #256.

Il confronto `scripts/store_source_drift.py` accetta **HEAD GitHub osservati esternamente**, con SHA completi, e li confronta con il `source_sha` del Release Kit. Non legge la rete, non assume che una fotografia storica sia ancora corrente e non certifica Store.

Formato `observations.json`:

```json
{
  "schema_version": 1,
  "authority": "GITHUB_HEAD_OBSERVATION_ONLY",
  "observed_at": "2026-12-10",
  "repositories": [
    {"repository": "riccardopinato/World-Days", "head_sha": "40_hex_chars_from_authenticated_GitHub"}
  ]
}
```

Per l'esecuzione reale, sostituire il valore-esempio con il **vero** SHA del branch default osservato e includere ogni repository del dossier. Non usare dati fittizi nei report di produzione.

```bash
python3 scripts/store_source_drift.py --observations observations.json --out build/store-ops/head-drift.json
python3 -m unittest discover -s tests/store_readiness -p 'test_store_source_drift.py' -v
```

Esito `UNCHANGED`: SHA combacia **solo nei dati osservati forniti**, non è Play PASS. Esito `STALE_PIN` o `NOT_OBSERVED`: exit 2, conservare snapshot e aggiornare sorgente/manifest/document-proof dopo verifica. Record extra relativi ai repo non-Store sono ammessi. Input duplicati, SHA non validi o contratto senza autorità osservativa generano errore senza report success.

Le 14 azioni di release, 100 controlli, firma, test fisici, Play Console, owner gate e World Days HOLD rimangono invariati. Una osservazione successiva può invalidare la fotografia precedente.

## B2 — acquisizione dei HEAD reali con accesso esplicito

`scripts/store_source_observer.py` consulta i branch `main` dei 24 repository del dossier direttamente dalle API GitHub, usando **solo** il token in `APP_FACTORY_SOURCE_READ_TOKEN`, con permessi di lettura sui repository sorgente. Senza questo token termina con codice 2 **prima di qualsiasi richiesta di rete**; non utilizza segreti o permessi impliciti e non crea nessun servizio o schedulazione.

```bash
# Impostare APP_FACTORY_SOURCE_READ_TOKEN tramite gestore credenziali, senza incollarlo nei log.
python3 scripts/store_source_observer.py --out build/store-ops/head-observations.json --report build/store-ops/head-drift.json
python3 -m unittest discover -s tests/store_readiness -p 'test_store_source_observer.py' -v
```

Il token non viene scritto nei report. Se un repository è inaccessibile, l'osservazione è incompleta e l'esito è bloccante; nessuna corrispondenza parziale viene trasformata in PASS generale. `UNCHANGED` prova esclusivamente che lo SHA sorgente coincide al momento dell'osservazione. I 14 gate di release e le 100 voci advisory rimangono indipendenti. **Non è stata impostata una schedulazione GitHub Actions** né modificata la protezione del branch; qualsiasi automazione periodica richiede prima disponibilità legittima del token e verifica owner.
