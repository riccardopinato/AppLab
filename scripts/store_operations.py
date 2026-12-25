"""Deterministic Play Console handoff for AppLab's SHA-pinned Release Kit snapshots.

Produces PREPARATION ONLY tasks, never device evidence, certification, or Play changes.
No secrets, account credentials, Play API calls, network calls, or timestamps.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
import re
import sys

from store_readiness import git_blob_sha, validate_catalog, validate_gate_applicability

SHA = re.compile(r"^[0-9a-f]{40}$")
VALID = {"PASS", "FAIL", "BLOCKED", "NOT_VERIFIED", "NOT_APPLICABLE"}

# A pending documentation gate is not proof even if the app self-declares PASS.
GATE_ACTIONS = {
    "privacy_public": ("owner", "Pubblicare e verificare Privacy Policy HTTPS stabile, coerente con SDK e dati reali."),
    "privacy_in_app": ("engineering", "Verificare accesso alla Privacy Policy dentro l'app e la corrispondenza con la versione pubblica."),
    "data_safety": ("owner", "Confermare questionario Data Safety dopo inventario SDK e flussi nell'AAB finale."),
    "permission_disclosures": ("engineering", "Riconciliare merged manifest, permessi, disclosure in-app e uso effettivo."),
    "support_contact": ("owner", "Definire contatto supporto funzionante e verificarne la presenza nella scheda Store."),
    "signed_release": ("engineering", "Produrre solo su autorizzazione un AAB firmato con SHA, versione, sorgente e certificato tracciati."),
    "physical_qa": ("device", "Provare l'artifact esatto su telefono reale; registrare osservazioni e regressioni."),
    "store_listing": ("engineering", "Preparare descrizioni/localizzazioni veritiere rispetto alle funzioni realmente integrate."),

    "store_assets": ("engineering", "Preparare icona, feature graphic e screenshot dell'interfaccia finale; verificare i formati."),
    "play_console": ("owner", "Completare Play Console: contenuti app, classificazione, target, accesso tester e release review."),
    "account_deletion": ("owner", "Verificare cancellazione account e dati in-app + collegamento web esterno, se applicabile."),
    "ads_consent": ("device", "Testare UMP/AdMob, privacy options, no-fill, test ads e frequenze su build finale."),
    "billing_verification": ("owner", "Verificare prodotti Play Billing, acquisto/ripristino/rimborso e i rispettivi backend."),
    "fgs_declaration": ("owner", "Verificare tipi/permessi Foreground Service e le dichiarazioni Play Console."),
}
OWNER_CHOICES = (
    "Confermare nome sviluppatore, canale di supporto e sito controllato (non inserire dati personali nel repo).",
    "Definire categoria, mercati/paesi, prezzo o modello gratuito e pubblico/età destinataria.",
    "Rispondere ai questionari Play Console su app content, classificazione e dati effettivi.",
    "Se l’account personale è stato creato dopo il 13/11/2023: pianificare almeno 12 tester in closed test con opt-in continuo di 14 giorni prima di richiedere accesso production.",
)
COMMON_DEVICE = (
    "Verificare installazione pulita, aggiornamento conservativo e avvio a freddo dell'esatto artifact.",
    "Confrontare SHA-256 e firma del pacchetto col run di build e con la release distribuita.",
)
SOURCE = "APPLAB_STORE_READINESS_SNAPSHOT_ONLY"
AUTHORITIES = {"PREPARATION_ONLY", "ADVISORY_ONLY"}


class HandoffError(ValueError):
    pass


def _read(path: Path) -> dict:
    item = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(item, dict):
        raise HandoffError("Expected object: " + str(path))
    return item


def build(root: Path) -> dict:
    directory = root / "integration" / "store-readiness"
    inventory = _read(directory / "apps.json")
    projection = _read(root / "frontend" / "public" / "store-readiness" / "reports.json")
    records, checks = inventory.get("apps"), projection.get("apps")
    if (inventory.get("schema_version") != 1 or not isinstance(records, list)
            or not isinstance(checks, list) or not records or len(records) != len(checks)
            or projection.get("authority") != "ADVISORY_ONLY"
            or projection.get("release_authority") != "NONE"):
        raise HandoffError("Invalid source inventory or advisory report")
    catalog_path = directory / "catalog_snapshot.json"
    if not catalog_path.is_file():
        raise HandoffError("Missing canonical catalog snapshot")
    catalog_raw = catalog_path.read_bytes()
    if (git_blob_sha(catalog_raw) != inventory.get("catalog_blob_sha")
            or projection.get("catalog_blob_sha") != inventory.get("catalog_blob_sha")):
        raise HandoffError("Catalog snapshot/source pin mismatch")
    controls = validate_catalog(json.loads(catalog_raw))
    mapped_gates = {c.get("manifest_gate") for c in controls if c.get("manifest_gate")}
    if mapped_gates != set(GATE_ACTIONS):
        raise HandoffError("Catalog Release Kit mapping drift")
    if len({a.get("repository") for a in records}) != len(records):
        raise HandoffError("Duplicate repo in source inventory")
    by_repo = {a["repository"]: a for a in checks}
    if set(by_repo) != {a["repository"] for a in records}:
        raise HandoffError("Source/report repo mismatch")
    output = []
    for app in records:
        name, repo = app["name"], app["repository"]
        report = by_repo[repo]
        source_sha, manifest_blob = app.get("source_sha"), app.get("manifest_blob_sha")
        if not (isinstance(source_sha, str) and SHA.fullmatch(source_sha)
                and isinstance(manifest_blob, str) and SHA.fullmatch(manifest_blob)):
            raise HandoffError("Unpinned source: " + repo)
        rel = app.get("manifest")
        if not isinstance(rel, str):
            raise HandoffError("Manifest path absent: " + repo)
        manifest_path = (directory / rel).resolve()
        if not manifest_path.is_relative_to(directory.resolve()) or not manifest_path.is_file():
            raise HandoffError("Snapshot missing/outside root: " + repo)
        raw = manifest_path.read_bytes()
        manifest = json.loads(raw)
        gates, caps = manifest.get("gates"), manifest.get("capabilities")
        if (git_blob_sha(raw) != manifest_blob or manifest.get("release_kit_version") != 1
                or manifest.get("app", {}).get("repository") != repo
                or not isinstance(gates, dict) or set(gates) != set(GATE_ACTIONS)
                or not isinstance(caps, dict)):
            raise HandoffError("Snapshot integrity/shape mismatch: " + repo)
        try:
            declared_na = validate_gate_applicability(gates, caps)
        except ValueError as err:
            raise HandoffError(f"Invalid declared applicability: {repo}: {err}") from err
        if (report.get("source_sha") != source_sha
                or report.get("manifest_git_blob_sha") != manifest_blob
                or report.get("verdict") != "NOT_STORE_READY"
                or report.get("store_certified") is not False
                or report.get("manifest_integrity") != "EXACT_BLOB_MATCH"
                or len(report.get("controls", [])) != 100
                or report.get("counts", {}).get("PASS", 0) != 0
                or any(c.get("independently_verified") is not False for c in report["controls"])):
            raise HandoffError("Untrusted/mismatched report: " + repo)
        gates_from_source = {k: v.get("status") for k, v in gates.items()}
        if report.get("gates") != gates_from_source:
            raise HandoffError("Gate projection differs from source: " + repo)
        actual = report["controls"]
        if ([ (x.get("id"), x.get("group"), x.get("title"), x.get("manifest_gate"))
              for x in actual ] !=
            [ (x["id"], x["group"], x["title"], x.get("manifest_gate"))
              for x in controls ]):
            raise HandoffError("Control catalog mapping drift: " + repo)
        if len({x["id"] for x in actual}) != 100:
            raise HandoffError("Repeated or missing control ID: " + repo)
        counts = {s: sum(c.get("status") == s for c in actual) for s in VALID}
        if report.get("counts") != counts:
            raise HandoffError("Report status counts drift: " + repo)
        for control in actual:
            gate = control["manifest_gate"]
            claimed = gates_from_source[gate] if gate else None
            expected = (claimed if claimed in {"FAIL", "BLOCKED", "NOT_APPLICABLE"}
                        else "NOT_VERIFIED")
            basis = f"capabilities.{declared_na[gate]}=false" if gate in declared_na else None
            if (control.get("declared_status") != claimed
                    or control.get("status") != expected
                    or control.get("independently_verified") is not False
                    or ("declared_applicability_basis" in control and control["declared_applicability_basis"] != basis)):
                raise HandoffError("Untrusted control state: " + repo)
        tasks = {"engineering": ["Verificare targetSdk >= 36 per nuove app e aggiornamenti Android smartphone da agosto 2026; controllare merged manifest e requisiti Play correnti."], "device": list(COMMON_DEVICE), "owner": list(OWNER_CHOICES)}
        gate_states = {}
        for gate, (actor, description) in GATE_ACTIONS.items():
            value = gates[gate].get("status")
            if value not in VALID:
                raise HandoffError("Invalid gate state: " + repo + ":" + gate)
            gate_states[gate] = value
            if value != "NOT_APPLICABLE":
                # Even a declarative PASS is not trusted proof; tasks remain pending.
                tasks[actor].append(description)
        if caps.get("ads"):
            tasks["owner"].append("Registrare sito sviluppatore nel Play Store, pubblicare app-ads.txt con publisher ID reale e verificare lo stato in AdMob.")
        if caps.get("accounts"):
            tasks["engineering"].append("Verificare autenticazione, uscita, recupero, export ed eliminazione dati lato backend.")
        if caps.get("cloud_sync"):
            tasks["device"].append("Provare sincronizzazione tra dispositivi, offline, conflitti, restore e cancellazione server.")
        if caps.get("foreground_service"):
            tasks["device"].append("Provare avvio/arresto, notifiche e limiti OEM del servizio in primo piano.")
        if caps.get("sensitive_permissions"):
            tasks["device"].append("Verificare richiesta/negazione/revoca dei permessi su device e merged manifest finale.")
        block = app.get("known_external_blockers", [])
        if not isinstance(block, list) or any(not isinstance(x, str) for x in block):
            raise HandoffError("Invalid external blockers: " + repo)
        # Explicit owner-controlled release hold: never infer authorization from a free-text note.
        hold = app.get("release_hold", False)
        if type(hold) is not bool:
            raise HandoffError("Release hold must be Boolean: " + repo)
        if repo == "riccardopinato/World-Days" and hold is not True:
            raise HandoffError("World Days release HOLD must be explicitly preserved")
        links = manifest.get("links", {})
        output.append({
            "name": name, "repository": repo, "package_id": manifest["app"].get("application_id"),
            "source_sha": source_sha, "manifest_git_blob_sha": manifest_blob,
            "source_type": SOURCE, "store_certified": False, "release_authorized": False,
            "status": "OWNER_HOLD" if hold else "NOT_STORE_READY",
            "release_hold": hold, "gate_counts": dict(Counter(gate_states.values())),
            "capabilities": caps, "reported_links_unverified": links,
            "documents": manifest.get("documents", {}),
            "tasks": tasks, "known_external_blockers": block,
        })
    return {
        "schema_version": 1, "record_type": "PLAY_CONSOLE_PREPARATION_HANDOFF",
        "authority": "PREPARATION_ONLY", "release_authority": "NONE",
        "snapshot_date": inventory.get("snapshot_date"),
        "catalog_blob_sha": inventory.get("catalog_blob_sha"),
        "apps": output,
    }


def markdown(data: dict) -> str:
    lines = [
        "# Fascicoli di preparazione Google Play — App Factory",
        "",
        "**PREPARATION ONLY — non certificazione, non rilascio, non accesso a Play Console.**",
        "Snapshot statico " + str(data["snapshot_date"]) + "; prima di un rilascio ricontrollare il `main` corrente, le dipendenze e l'AAB esatto.",
        "Gli stati del manifest e i link presenti sono *dichiarazioni*, non prove indipendenti.",
        "",
    ]
    for row in data["apps"]:
        lines += [
            "## " + row["name"],
            "",
            "- Repository: `" + row["repository"] + "`",
            "- Package: `" + str(row["package_id"]) + "`",
            "- Source SHA del campione: `" + row["source_sha"] + "`",
            "- Stato: **" + row["status"] + "**" + (" — DIVIETO di riprendere la pubblicazione senza nuova autorizzazione" if row["release_hold"] else ""),
            "",
        ]
        for category, label in (("engineering", "Codice e documenti (assistente)"),
                                ("device", "Test osservabili su dispositivi"),
                                ("owner", "Account e dichiarazioni (titolare)")):
            lines += ["### " + label, ""]
            lines.extend("- [ ] " + task for task in row["tasks"][category])
            lines.append("")
        if row["known_external_blockers"]:
            lines += ["### Blocchi specifici già noti", ""]
            lines.extend("- " + s for s in row["known_external_blockers"])
            lines.append("")
    lines += [
        "## Fonti Google ufficiali da ricontrollare alla submission",
        "",
        "- https://support.google.com/googleplay/android-developer/answer/9859455",
        "- https://support.google.com/googleplay/android-developer/answer/18265346",
        "- https://support.google.com/googleplay/android-developer/answer/14151465",
        "- https://support.google.com/googleplay/android-developer/answer/11926878",
        "- https://support.google.com/googleplay/android-developer/answer/13392821",
        "- https://support.google.com/admob/answer/9363762",
        "",
        "Le risposte legali/commerciali, la pubblicazione di privacy, la scelta età/paesi/prezzo,",
        "l'accesso account, l'autorizzazione alla firma e l'invio a Play restano espliciti.",
        "Nessuna spunta è considerata effettuata senza prova verificabile.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--markdown", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = build(args.root)
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as err:
        print("PLAY_HANDOFF_INVALID: " + str(err), file=sys.stderr)
        return 2
    for target, content in (
        (args.json, json.dumps(data, ensure_ascii=False, indent=2) + "\n"),
        (args.markdown, markdown(data)),
    ):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    print("Play handoff created for " + str(len(data["apps"])) + " apps; NO publication/certification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
