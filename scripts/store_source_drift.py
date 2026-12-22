#!/usr/bin/env python3
"""Fail-closed comparison of pinned Play dossiers with supplied, separately observed GitHub HEADs.

No network, source mutation, Play action or independent release authority.
Observations are only as fresh/authentic as the process that supplied them.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

SHA = re.compile(r"^[0-9a-f]{40}$")
REPO = re.compile(r"^riccardopinato/[A-Za-z0-9._-]+$")


def compare(snapshot: dict, observations: dict) -> dict:
    apps = snapshot.get("apps")
    observed = observations.get("repositories")
    if (snapshot.get("schema_version") != 1 or not isinstance(apps, list)
            or not apps or observations.get("schema_version") != 1
            or observations.get("authority") != "GITHUB_HEAD_OBSERVATION_ONLY"
            or not isinstance(observed, list) or not observed
            or not isinstance(observations.get("observed_at"), str)
            or not observations["observed_at"]):
        raise ValueError("Invalid snapshot or source observation contract")

    pins = {}
    for app in apps:
        repo, sha = app.get("repository"), app.get("source_sha")
        if (not isinstance(repo, str) or not REPO.fullmatch(repo)
                or not isinstance(sha, str) or not SHA.fullmatch(sha) or repo in pins):
            raise ValueError("Duplicate or invalid release-kit source pin")
        pins[repo] = app

    heads = {}
    for row in observed:
        repo, sha = row.get("repository"), row.get("head_sha")
        if (not isinstance(repo, str) or not REPO.fullmatch(repo)
                or not isinstance(sha, str) or not SHA.fullmatch(sha) or repo in heads):
            raise ValueError("Duplicate or invalid observed HEAD")
        manifest_blob = row.get("manifest_blob_sha")
        if "manifest_blob_sha" in row and (
                not isinstance(manifest_blob, str) or not SHA.fullmatch(manifest_blob)):
            raise ValueError("Invalid observed release-kit manifest blob")
        heads[repo] = (sha, manifest_blob)

    results = []
    for repo, app in sorted(pins.items()):
        pin = app["source_sha"]
        head, observed_blob = heads.get(repo, (None, None))
        state = "NOT_OBSERVED" if head is None else ("UNCHANGED" if pin == head else "STALE_PIN")
        pinned_blob = app.get("manifest_blob_sha")
        if "manifest_blob_sha" in app and (
                not isinstance(pinned_blob, str) or not SHA.fullmatch(pinned_blob)):
            raise ValueError("Invalid pinned release-kit manifest blob")
        manifest_state = "NOT_COMPARED"
        if observed_blob is not None and pinned_blob is not None:
            manifest_state = ("SAME_BLOB" if observed_blob == pinned_blob else "CHANGED_BLOB")
            if state == "UNCHANGED" and manifest_state == "CHANGED_BLOB":
                raise ValueError("Conflicting manifest blobs for the same source commit")
        evidence_state = {
            "UNCHANGED": "SOURCE_MATCH_ONLY",
            "STALE_PIN": "STALE_SOURCE",
            "NOT_OBSERVED": "SOURCE_NOT_OBSERVED",
        }[state]
        results.append({
            "repository": repo, "dossier_name": app["name"],
            "pinned_source_sha": pin, "observed_head_sha": head, "state": state,
            "exact_build_evidence_state": evidence_state,
            "release_kit_manifest": {
                "path": "release-kit/manifest.json",
                "state": manifest_state,
                "pinned_blob_sha": pinned_blob,
                "observed_blob_sha": observed_blob,
                "bytes_reusable": manifest_state == "SAME_BLOB",
            },
            "next_gate": ("NO_NEW_HEAD_DELTA; RECHECK_RELEASE_GATE_EVIDENCE" if state == "UNCHANGED"
                          else "REVERIFY_GITHUB_ACCESS" if state == "NOT_OBSERVED"
                          else "REGENERATE_SOURCE_RELEASE_KIT_AND_DOCUMENT_PROBES"),
            "release_hold": app.get("release_hold") is True,
            "release_authorized": False, "store_certified": False,
        })
    counts = {state: sum(row["state"] == state for row in results)
              for state in ("UNCHANGED", "STALE_PIN", "NOT_OBSERVED")}
    return {
        "schema_version": 1, "record_type": "PLAY_SOURCE_HEAD_DRIFT_ADVISORY",
        "authority": "OBSERVATION_ONLY_NOT_RELEASE_VERIFICATION",
        "release_authority": "NONE", "independent_store_pass": 0,
        "observed_at": observations["observed_at"],
        "snapshot_date": snapshot.get("snapshot_date"),
        "counts": {"app_snapshots": len(results), **counts},
        "all_pins_current_in_supplied_observation": counts["STALE_PIN"] == counts["NOT_OBSERVED"] == 0,
        "apps": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--snapshot", type=Path,
                        default=root / "integration/store-readiness/apps.json")
    parser.add_argument("--observations", type=Path, required=True,
                        help="External, explicit list of observed GitHub repository HEADs")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        obs = json.loads(args.observations.read_text(encoding="utf-8"))
        result = compare(snapshot, obs)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("SOURCE_HEAD_DRIFT_INVALID:", exc, file=sys.stderr)
        return 2
    print(json.dumps(result["counts"], sort_keys=True))
    return 0 if result["all_pins_current_in_supplied_observation"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
