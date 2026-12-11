#!/usr/bin/env python3
"""P2 batch 2: source-bound technical triage, never Store gate closure."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from p2_closure import generate as generate_p2

FOCUS = {
    "riccardopinato/ArtDrift-Infinite-Art-Gallery": "canvas, bitmap decode/cache, offline thumbnails",
    "riccardopinato/GalleryDrift": "device gallery, bitmap memory, scoped photo permissions",
    "riccardopinato/FrameLab-Google-AI-Studio": "image processing, bitmap memory, generated target SDK",
}
TECHNICAL_GATES = ("privacy_in_app", "data_safety", "permission_disclosures",
                   "signed_release", "physical_qa", "ads_consent",
                   "billing_verification", "fgs_declaration")


def build(root: Path) -> dict:
    upstream = generate_p2(root)
    rows = []
    for app in upstream["apps"]:
        gates = {g["gate"]: g for g in app["gate_actions"]}
        if len(gates) != 14:
            raise ValueError("Incomplete P2 gate set: " + app["repository"])
        checks = []
        for gate in TECHNICAL_GATES:
            item = gates[gate]
            checks.append({
                "gate": gate,
                "status": "NOT_APPLICABLE_DECLARED_ONLY"
                    if item["p2_status"] == "DECLARED_NA_NOT_EXTERNALLY_VERIFIED"
                    else "TECHNICAL_EVIDENCE_REQUIRED",
                "requires": item["responsible_lanes"],
                "closed": False,
            })
        docs = app["source_documents"]
        rows.append({
            "name": app["name"], "repository": app["repository"],
            "source_sha": app["source_sha"],
            "manifest_git_blob_sha": app["manifest_git_blob_sha"],
            "privacy_ui_reference": docs["privacy_in_app"]["state"],
            "source_listing_reference": docs["store_listing"]["state"],
            "focus": FOCUS.get(app["repository"]),
            "checks": checks,
            "release_hold": app["release_hold"],
            "store_ready": False,
        })
    if (len(rows) != 24 or len(set(r["repository"] for r in rows)) != 24
            or len([r for r in rows if r["focus"]]) != 3
            or sum(r["release_hold"] for r in rows) != 1
            or not next(r for r in rows if r["repository"] == "riccardopinato/World-Days")["release_hold"]
            or upstream["counts"]["independent_pass"] != 0):
        raise ValueError("P2 technical triage invariant failed")
    return {
        "schema_version": 1, "record_type": "PLAY_P2_TECHNICAL_TRIAGE_BATCH2",
        "authority": "SOURCE_TRIAGE_ONLY", "release_authority": "NONE",
        "upstream_source_probe_checked_at": upstream["source_probe_checked_at"],
        "factory_baseline_sha": upstream["factory_baseline_sha"],
        "counts": {
            "apps": len(rows), "gates": upstream["counts"]["gates"],
            "technical_check_slots": len(rows) * len(TECHNICAL_GATES),
            "privacy_ui_source_references": sum(
                r["privacy_ui_reference"] == "FILE_PRESENT_AT_SOURCE_SHA_ONLY" for r in rows),
            "source_listing_references": sum(
                r["source_listing_reference"] == "FILE_PRESENT_AT_SOURCE_SHA_ONLY" for r in rows),
            "technical_checks_closed": 0, "store_certified": 0,
        },
        "priority_work": [
            {"repository": repo, "risk": risk,
             "next_evidence": [
                 "Exact-source build metadata and dependency/merged-manifest inventory",
                 "APK/AAB DEX byte totals and bundle explorer percentages where available",
                 "Real-device P90 anonymous RSS+swap and bitmap allocation by RAM tier and app state",
             ], "completed": False}
            for repo, risk in FOCUS.items()
        ],
        "apps": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = build(args.root)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("P2_TECHNICAL_TRIAGE_INVALID: " + str(exc), file=sys.stderr)
        return 2
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    print("P2 technical batch2: 24 pinned app worklists; 0 independent closures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
