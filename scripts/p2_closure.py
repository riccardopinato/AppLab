#!/usr/bin/env python3
"""P2 per-app evidence worklist. Advisory only; no Play, signing, or runtime operations."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

from store_operations import GATE_ACTIONS, VALID, build as build_handoff

SOURCE = "SOURCE_FILE_EXISTS_AT_PINNED_GIT_SHA_ONLY"
ROUTES = ("CODE_DOCS", "DEVICE", "OWNER_LEGAL", "PLAY_CONSOLE", "SIGNED_ARTIFACT")
DOCUMENT_KEYS = ("data_inventory", "release_checklist", "store_listing", "privacy_in_app")
SHA = re.compile(r"^[0-9a-f]{40}$")

# Multiple responsibility lanes are deliberate. No lane may alone certify a gate.
GATE_CLOSE = {
    "privacy_public": (("CODE_DOCS", "OWNER_LEGAL", "PLAY_CONSOLE"),
        "App-specific policy approved by the operator, publicly accessible HTTPS URL and matching Play listing."),
    "privacy_in_app": (("CODE_DOCS", "DEVICE"),
        "Verify the final app opens the approved policy on-device; source-file presence is insufficient."),
    "data_safety": (("CODE_DOCS", "OWNER_LEGAL", "PLAY_CONSOLE", "SIGNED_ARTIFACT"),
        "Compare SDK/transitive dependencies, merged manifest, network/retention with final AAB; owner submits accurate Data safety."),
    "permission_disclosures": (("CODE_DOCS", "DEVICE", "PLAY_CONSOLE"),
        "Inspect exact merged permissions and contextual user disclosure; validate runtime prompts and any Console declarations."),
    "support_contact": (("OWNER_LEGAL", "PLAY_CONSOLE"),
        "Operator approves a functioning support contact and proves the Store listing contains it."),
    "signed_release": (("CODE_DOCS", "OWNER_LEGAL", "SIGNED_ARTIFACT"),
        "Explicit owner authorization, immutable source/AAB SHA-256, upload certificate and package continuity."),
    "physical_qa": (("DEVICE", "SIGNED_ARTIFACT"),
        "Real-device matrix and upgrade/install evidence bound to the exact package/signature/artifact."),
    "store_listing": (("CODE_DOCS", "OWNER_LEGAL", "PLAY_CONSOLE"),
        "App-specific localized listing reviewed against implemented functionality and approved in Console."),
    "store_assets": (("CODE_DOCS", "DEVICE", "OWNER_LEGAL"),
        "Actual app screenshot/device evidence, licensed icon/graphics and owner approval."),
    "play_console": (("OWNER_LEGAL", "PLAY_CONSOLE", "SIGNED_ARTIFACT"),
        "Account declarations, app access, target age, countries, app content, testing and explicit release approval."),
    "account_deletion": (("CODE_DOCS", "DEVICE", "OWNER_LEGAL", "PLAY_CONSOLE"),
        "If account creation exists, functional deletion in-app and external web route, retention disclosure and Console URL."),
    "ads_consent": (("CODE_DOCS", "DEVICE", "OWNER_LEGAL"),
        "If ads enabled, validate actual SDK/consent/revocation/options, app-ads.txt and test ads on final build."),
    "billing_verification": (("CODE_DOCS", "DEVICE", "PLAY_CONSOLE"),
        "If purchases enabled, actual Play products, purchase/restore/revoke/refund/entitlement tests."),
    "fgs_declaration": (("CODE_DOCS", "DEVICE", "PLAY_CONSOLE"),
        "If FGS enabled, merged service types, necessity, start/stop/notification/device evidence and Console declarations."),
}

def _read(path: Path) -> dict:
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return obj

def generate(root: Path) -> dict:
    base = build_handoff(root)  # Existing immutable 100-control and 14-gate validator.
    inventory = _read(root / "integration/store-readiness/apps.json")
    ledger = _read(root / "integration/store-readiness/p2/source_document_probes.json")
    if (ledger.get("schema_version") != 1
            or ledger.get("record_type") != "P2_DECLARED_DOCUMENT_SOURCE_FILE_PROBES"
            or ledger.get("authority") != "GIT_FILE_PRESENCE_ONLY"
            or ledger.get("release_authority") != "NONE"
            or len(ledger.get("apps", [])) != len(base["apps"])
            or set(GATE_CLOSE) != set(GATE_ACTIONS)):
        raise ValueError("P2 source document ledger or gate mapping invalid")
    rows = ledger["apps"]
    by_repo = {r["repository"]: r for r in rows}
    manifest_index = {a["repository"]: a for a in inventory["apps"]}
    if len(by_repo) != len(rows) or set(by_repo) != set(manifest_index):
        raise ValueError("P2 source document cohort mismatch")
    out = []
    total_pins = 0
    distinct_files = set()
    open_gates = 0
    for app in base["apps"]:
        repo = app["repository"]
        inv = manifest_index[repo]
        proof = by_repo[repo]
        if (proof.get("source_sha") != inv["source_sha"]
                or proof.get("manifest_git_blob_sha") != inv["manifest_blob_sha"]):
            raise ValueError("P2 document proof is not source-pinned: " + repo)
        manifest = _read(root / "integration/store-readiness" / inv["manifest"])
        documents = manifest.get("documents", {})
        blob_map = proof.get("verified_file_blobs")
        if not isinstance(blob_map, dict) or set(blob_map) != set(DOCUMENT_KEYS):
            raise ValueError("P2 incomplete document proof: " + repo)
        source_documents = {}
        for key in DOCUMENT_KEYS:
            path, blob = documents.get(key), blob_map[key]
            if path is None:
                if blob is not None:
                    raise ValueError("P2 Git blob asserted for missing document: " + repo + ":" + key)
                source_documents[key] = {"state": "NOT_DECLARED", "path": None, "git_blob_sha": None}
                continue
            if (not isinstance(path, str) or not path or path.startswith("/")
                    or ".." in Path(path).parts or not isinstance(blob, str)
                    or SHA.fullmatch(blob) is None):
                raise ValueError("P2 invalid referenced document/blob: " + repo + ":" + key)
            total_pins += 1
            distinct_files.add((repo, path, blob))
            source_documents[key] = {"state": "FILE_PRESENT_AT_SOURCE_SHA_ONLY",
                                     "path": path, "git_blob_sha": blob}
        conditional = {
            "account_deletion": "accounts", "ads_consent": "ads",
            "billing_verification": "in_app_purchases", "fgs_declaration": "foreground_service",
        }
        for gate, cap in conditional.items():
            value = app["capabilities"].get(cap)
            if type(value) is not bool or ((manifest["gates"][gate]["status"] == "NOT_APPLICABLE") == value):
                raise ValueError("P2 conditional capability/gate mismatch: " + repo + ":" + gate)
        gates = []
        for gate, (actor, description) in GATE_ACTIONS.items():
            state = manifest["gates"][gate]["status"]
            if state not in VALID:
                raise ValueError("P2 invalid gate declaration: " + repo + ":" + gate)
            applicable = state != "NOT_APPLICABLE"
            if applicable:
                open_gates += 1
            routes, closure = GATE_CLOSE[gate]
            gates.append({
                "gate": gate, "manifest_declared_status": state,
                "p2_status": "OPEN_REQUIRES_INDEPENDENT_EVIDENCE" if applicable
                             else "DECLARED_NA_NOT_EXTERNALLY_VERIFIED",
                "responsible_lanes": list(routes) if applicable else [],
                "preparation_task": description if applicable else None,
                "required_closure_evidence": closure if applicable else None,
                "independently_certified": False,
            })
        flags = app["capabilities"]
        specialty = [key for key, enabled in flags.items() if enabled is True]
        out.append({
            "name": app["name"], "repository": repo,
            "package_id": app["package_id"],
            "source_sha": app["source_sha"],
            "manifest_git_blob_sha": app["manifest_git_blob_sha"],
            "source_document_probe": SOURCE,
            "source_documents": source_documents,
            "declared_capability_flags_requiring_review": specialty,
            "gate_actions": gates,
            "tasks": app["tasks"], "known_external_blockers": app["known_external_blockers"],
            "release_hold": app["release_hold"],
            "release_authorized": False, "store_certified": False,
            "status": app["status"],
        })
    if (len(out) != 24 or total_pins != 64 or len(distinct_files) != 52
            or not any(a["release_hold"] for a in out)
            or sum(a["release_hold"] for a in out) != 1
            or not next(a for a in out if a["repository"] == "riccardopinato/World-Days")["release_hold"]):
        raise ValueError("P2 portfolio invariants or owner hold lost")
    framelab = [a for a in out if a["package_id"] == "com.framelab.framelab"]
    if (len(framelab) != 1
            or framelab[0]["repository"] != "riccardopinato/FrameLab-Google-AI-Studio"
            or any("IDENTITY_COLLISION" in repr(a["known_external_blockers"]) for a in framelab)
            or "riccardopinato/app-fotografia" in manifest_index):
        raise ValueError("P2 canonical FrameLab identity violated")
    return {
        "schema_version": 1, "record_type": "PLAY_P2_SOURCE_BOUND_CLOSURE_WORKLIST",
        "authority": "PREPARATION_ONLY", "release_authority": "NONE",
        "source_probe_authority": SOURCE,
        "source_probe_checked_at": ledger["verified_on"],
        "factory_baseline_sha": ledger["factory_baseline_sha"],
        "snapshot_date": base["snapshot_date"],
        "counts": {"apps": len(out), "gates": len(out) * len(GATE_CLOSE),
                   "gates_open_for_evidence": open_gates, "source_file_presence_proofs": total_pins,
                   "distinct_source_files": len(distinct_files),
                   "store_certified": 0, "independent_pass": 0},
        "apps": out,
    }

def markdown(app: dict, summary: dict) -> str:
    lines = [
        "# P2 — " + app["name"] + " · fascicolo per interventi",
        "",
        "**SOLO PREPARAZIONE.** Esistenza file Git ≠ conformità privacy/Play, firma, prova dispositivo o PASS.",
        "",
        "- Repository: `" + app["repository"] + "`",
        "- Package dichiarato: `" + str(app["package_id"]) + "`",
        "- Fonte: `" + app["source_sha"] + "`",
        "- Blob manifest: `" + app["manifest_git_blob_sha"] + "`",
        "- Stato: **" + app["status"] + "**" + (" — HOLD del titolare, nessun release/signing." if app["release_hold"] else ""),
        "",
        "## Documenti sorgente verificati come file",
        "",
        "| Campo | Percorso dichiarato | Stato | Blob Git |",
        "|---|---|---|---|",
    ]
    for key, doc in app["source_documents"].items():
        lines.append("| " + key + " | `" + str(doc["path"]) + "` | " + doc["state"]
                     + " | `" + str(doc["git_blob_sha"]) + "` |")
    lines += ["", "## Registro di chiusura: 14 gate (nessuna evidenza esterna accettata)", "",
              "| Gate | Stato P2 | Responsabili |", "|---|---|---|"]
    for row in app["gate_actions"]:
        lanes = ", ".join(row["responsible_lanes"]) if row["responsible_lanes"] else "Solo N/A dichiarato"
        lines.append("| " + row["gate"] + " | " + row["p2_status"] + " | " + lanes + " |")
    lines += ["", "## Prove richieste prima di chiudere ogni gate", ""]
    for row in app["gate_actions"]:
        if row["preparation_task"]:
            lines += ["- [ ] **" + row["gate"] + "** — Attività: " + row["preparation_task"]
                      + " **Prova per chiusura:** " + row["required_closure_evidence"]]
    for lane, title in (("engineering", "Codice e documenti — implementabile via PR"),
                        ("device", "Dispositivo reale — non simulare"),
                        ("owner", "Titolare / legale / Play Console — non delegare tacitamente")):
        lines += ["", "## " + title, ""]
        lines.extend("- [ ] " + task for task in app["tasks"][lane])
    if app["known_external_blockers"]:
        lines += ["", "## Blocchi specifici", ""]
        lines.extend("- " + v for v in app["known_external_blockers"])
    lines += ["", "Per chiudere serve una prova concreta verificata e legata a fonte/artefatto/contesto.",
              "Un file dichiarato, un URL non controllato o una CI verde NON chiudono un gate.", ""]
    return "\n".join(lines)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--per-app-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = generate(args.root)
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as err:
        print("PLAY_P2_INVALID: " + str(err), file=sys.stderr)
        return 2
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.per_app_dir.mkdir(parents=True, exist_ok=True)
    for app in data["apps"]:
        slug = app["repository"].split("/")[1]
        if not re.fullmatch(r"[A-Za-z0-9._-]+", slug):
            raise ValueError("Unsafe repo slug")
        (args.per_app_dir / (slug + ".md")).write_text(markdown(app, data), encoding="utf-8")
    counts = data["counts"]
    print(f"P2 source-only worklists: {counts['apps']} apps, {counts['gates']} gates, "
          f"{counts['source_file_presence_proofs']} declared document references / "
          f"{counts['distinct_source_files']} distinct Git files, zero Store certification")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
