#!/usr/bin/env python3
"""Read-only, fail-closed Store Readiness projection; never issues certification."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

VALID = {"PASS", "FAIL", "BLOCKED", "NOT_VERIFIED", "NOT_APPLICABLE"}
# Mirror the existing Release Kit v1 applicability contract at Core 74280186.
REQUIRED_GATES = frozenset((
    "privacy_public", "privacy_in_app", "data_safety", "permission_disclosures",
    "support_contact", "signed_release", "physical_qa", "store_listing",
    "store_assets", "play_console",
))
CONDITIONAL_GATES = {
    "account_deletion": "accounts", "ads_consent": "ads",
    "billing_verification": "in_app_purchases", "fgs_declaration": "foreground_service",
}
FEATURES = ("accounts", "ads", "in_app_purchases", "cloud_sync",
            "foreground_service", "sensitive_permissions")
EXPECTED_GATES = REQUIRED_GATES | set(CONDITIONAL_GATES)
SHA40 = re.compile(r"^[0-9a-f]{40}$")
REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def read_object(path: Path) -> dict:
    item = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(item, dict):
        raise ValueError(f"{path} is not a JSON object")
    return item


def git_blob_sha(content: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(content)).encode() + bytes([0]) + content).hexdigest()


def validate_catalog(catalog: dict) -> list:
    controls = catalog.get("controls")
    if (catalog.get("schema_version") != 1
            or catalog.get("authority") != "ADVISORY_CHECKLIST_ONLY"
            or not isinstance(controls, list) or len(controls) != 100):
        raise ValueError("Expected the canonical 100-control advisory catalog")
    if any(not isinstance(row, dict) or any(
            not isinstance(row.get(key), str) or not row[key].strip()
            for key in ("id", "group", "title")) for row in controls):
        raise ValueError("Malformed catalog control")
    ids = [row["id"] for row in controls]
    if len(set(ids)) != 100:
        raise ValueError("Invalid/duplicate catalog control IDs")
    mapped = [row["manifest_gate"] for row in controls if row.get("manifest_gate") is not None]
    if (any(not isinstance(gate, str) for gate in mapped)
            or len(mapped) != len(EXPECTED_GATES) or set(mapped) != EXPECTED_GATES):
        raise ValueError("Invalid/duplicate Release Kit gate mapping")
    return controls


def validate_gate_applicability(gates: dict, capabilities: dict) -> dict:
    """Check declared applicability only; never certify capability truth or PASS."""
    if not isinstance(gates, dict) or set(gates) != EXPECTED_GATES:
        raise ValueError("Missing or unknown Release Kit gate")
    if (not isinstance(capabilities, dict) or set(capabilities) != set(FEATURES)
            or any(type(capabilities.get(k)) is not bool for k in FEATURES)):
        raise ValueError("Release Kit capabilities must contain all six boolean flags")
    declared_na = {}
    for name in sorted(EXPECTED_GATES):
        gate = gates[name]
        if not isinstance(gate, dict) or not isinstance(gate.get("status"), str) or gate["status"] not in VALID:
            raise ValueError(f"Release Kit gate {name}: missing/malformed object or status")
        feature = CONDITIONAL_GATES.get(name)
        applies = feature is None or capabilities[feature] is True
        if applies and gate["status"] == "NOT_APPLICABLE":
            raise ValueError(f"Release Kit gate {name}: cannot be NOT_APPLICABLE")
        if not applies:
            if gate["status"] != "NOT_APPLICABLE":
                raise ValueError(f"Release Kit gate {name}: NOT_APPLICABLE required when capabilities.{feature}=false")
            declared_na[name] = feature
    return declared_na


def project(app: dict, base: Path, controls: list) -> dict:
    name = app.get("name", "Unknown app")
    repository = app.get("repository", "")
    path_value = app.get("manifest")
    summary = {
        "name": name, "repository": repository, "source_sha": app.get("source_sha"),
        "manifest_git_blob_sha": app.get("manifest_blob_sha"),
        "manifest_integrity": "NOT_VERIFIED",
        "verdict": "ONBOARDING_PENDING", "store_certified": False,
        "controls": [], "counts": {s: 0 for s in sorted(VALID)},
        "gates": {}, "blockers": [],
        "known_external_blockers": app.get("known_external_blockers", []),
        "authority": "ADVISORY_ONLY",
    }
    if not REPO.fullmatch(str(repository)):
        summary["verdict"] = "INVALID_SOURCE"
        summary["blockers"].append("Invalid repository identity")
        return summary
    if not path_value:
        summary["blockers"].append("No per-app Release Kit v1 manifest snapshot available")
        return summary
    src = app.get("source_sha") or ""
    expected_blob = app.get("manifest_blob_sha") or ""
    if not SHA40.fullmatch(src) or not SHA40.fullmatch(expected_blob):
        summary["verdict"] = "INVALID_SOURCE"
        summary["blockers"].append("Immutable source / blob identity missing")
        return summary
    path = (base / path_value).resolve()
    if not path.is_relative_to(base.resolve()) or not path.is_file():
        summary["verdict"] = "INVALID_SOURCE"
        summary["blockers"].append("Snapshot missing or outside inventory root")
        return summary
    blob = git_blob_sha(path.read_bytes())
    if blob != expected_blob:
        summary["verdict"] = "INVALID_SOURCE"
        summary["manifest_integrity"] = "FAIL"
        summary["blockers"].append("Git blob mismatch: snapshot bytes were changed")
        return summary
    summary["manifest_integrity"] = "EXACT_BLOB_MATCH"
    try:
        manifest = read_object(path)
    except (OSError, ValueError) as err:
        summary["verdict"] = "INVALID_SOURCE"
        summary["blockers"].append(f"Invalid manifest JSON: {err}")
        return summary
    identity = manifest.get("app", {})
    gates = manifest.get("gates", {})
    capabilities = manifest.get("capabilities", {})
    if (manifest.get("release_kit_version") != 1
            or not isinstance(identity, dict)
            or identity.get("repository") != repository
            or not isinstance(gates, dict) or not isinstance(capabilities, dict)):
        summary["verdict"] = "INVALID_SOURCE"
        summary["blockers"].append("Release Kit v1 identity or shape mismatch")
        return summary
    # Keep one invalid app isolated; a claimed N/A is only admissible for an
    # explicitly false conditional capability, not an independently proven exemption.
    try:
        declared_na = validate_gate_applicability(gates, capabilities)
    except ValueError as err:
        summary["verdict"] = "INVALID_SOURCE"
        summary["blockers"].append(str(err))
        return summary

    summary["package_id"] = identity.get("application_id")
    for item in controls:
        gate_name = item.get("manifest_gate")
        gate = gates[gate_name] if gate_name else {}
        declared = gate.get("status", "NOT_VERIFIED")
        # A self-declared PASS is not trusted proof. Fail-closed by default.
        status = declared if declared in {"FAIL", "BLOCKED", "NOT_APPLICABLE"} else "NOT_VERIFIED"
        row = {
            "id": item["id"], "group": item["group"], "title": item["title"],
            "status": status, "manifest_gate": gate_name,
            "declared_status": declared if gate_name else None,
            "independently_verified": False,
        }
        if gate_name in declared_na:
            row["declared_applicability_basis"] = f"capabilities.{declared_na[gate_name]}=false"
        summary["controls"].append(row)
    summary["counts"] = dict(Counter({state: sum(x["status"] == state for x in summary["controls"]) for state in VALID}))
    summary["gates"] = {key: value.get("status", "NOT_VERIFIED") for key, value in gates.items() if isinstance(value, dict)}
    for key, state in summary["gates"].items():
        if state == "PASS":
            summary["blockers"].append(f"Release Kit gate {key}: NOT_VERIFIED (declared PASS is not independent evidence)")
        elif state != "NOT_APPLICABLE":
            summary["blockers"].append(f"Release Kit gate {key}: {state}")
    # Deliberately never promote a manifest-only projection to Store Ready.
    summary["verdict"] = "FAIL" if any(x["status"] == "FAIL" for x in summary["controls"]) else "NOT_STORE_READY"
    return summary


def generate(catalog_path: Path, apps_path: Path) -> dict:
    controls = validate_catalog(read_object(catalog_path))
    config = read_object(apps_path)
    expected_catalog_blob = config.get("catalog_blob_sha")
    if not expected_catalog_blob or git_blob_sha(catalog_path.read_bytes()) != expected_catalog_blob:
        raise ValueError("Catalog bytes do not match the pinned Core Git blob")
    if config.get("schema_version") != 1 or not isinstance(config.get("apps"), list):
        raise ValueError("Invalid apps inventory")
    records = [project(x, apps_path.parent, controls) for x in config["apps"]]
    return {
        "schema_version": 1,
        "record_type": "STORE_READINESS_ADVISORY_PROJECTION",
        "authority": "ADVISORY_ONLY",
        "release_authority": "NONE",
        "catalog_id": "STORE_RELEASE_READINESS_100_V1",
        "catalog_origin": config.get("catalog_source"),
        "catalog_candidate_sha": config.get("catalog_candidate_sha"),
        "catalog_blob_sha": expected_catalog_blob,
        "snapshot_date": config.get("snapshot_date"),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "apps": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--apps", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        output = generate(args.catalog, args.apps)
    except (ValueError, OSError, json.JSONDecodeError) as err:
        print(f"STORE_READINESS_INVALID: {err}", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Store readiness advisory: {len(output['apps'])} apps; NO store certification issued.")
    for item in output["apps"]:
        print(f"  {item['name']}: {item['verdict']} ({item['counts'].get('NOT_VERIFIED',0)} unverified)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
