#!/usr/bin/env python3
"""Read only live GitHub main HEADs for pinned Play dossiers, then fail closed on drift.

Requires an explicitly supplied read-only token covering all source repositories.
No token => no network. No GitHub writes, Play operations, secret logs or releases.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

from store_source_drift import compare

ROOT = Path(__file__).resolve().parents[1]
SHA = re.compile(r"^[0-9a-f]{40}$")
REPO = re.compile(r"^riccardopinato/[A-Za-z0-9._-]+$")


def fetch_main_sha(repo: str, token: str) -> str:
    if not REPO.fullmatch(repo):
        raise ValueError("Invalid repository identity")
    url = "https://api.github.com/repos/" + repo + "/commits/main"
    req = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "User-Agent": "app-factory-source-observer",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urlopen(req, timeout=12) as response:
        obj = json.load(response)
    sha = obj.get("sha")
    if not isinstance(sha, str) or not SHA.fullmatch(sha):
        raise ValueError("Invalid GitHub commit identity")
    return sha


def collect(snapshot: dict, token: str, fetcher=fetch_main_sha) -> dict:
    if not token:
        raise ValueError("SOURCE_READ_TOKEN_MISSING")
    apps = snapshot.get("apps")
    if snapshot.get("schema_version") != 1 or not isinstance(apps, list) or not apps:
        raise ValueError("Invalid Play snapshot")
    seen, observations, blockers = set(), [], []
    for app in apps:
        repo = app.get("repository")
        if not isinstance(repo, str) or not REPO.fullmatch(repo) or repo in seen:
            raise ValueError("Invalid or duplicate release-kit repository")
        seen.add(repo)
        try:
            sha = fetcher(repo, token)
            if not isinstance(sha, str) or not SHA.fullmatch(sha):
                raise ValueError("Invalid external SHA")
            observations.append({"repository": repo, "head_sha": sha})
        except Exception as exc:
            # Do not log request headers, tokens or remote response bodies.
            blockers.append({"repository": repo, "state": "HEAD_OBSERVATION_BLOCKED",
                             "error_type": type(exc).__name__})
    return {
        "schema_version": 1, "authority": "GITHUB_HEAD_OBSERVATION_ONLY",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "repositories": observations, "blockers": blockers,
        "complete": not blockers and len(observations) == len(apps),
        "expected": len(apps),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot", type=Path,
                   default=ROOT / "integration/store-readiness/apps.json")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    args = p.parse_args(argv)
    try:
        snap = json.loads(args.snapshot.read_text(encoding="utf-8"))
        obs = collect(snap, os.getenv("APP_FACTORY_SOURCE_READ_TOKEN", ""))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(obs, indent=2) + "\n", encoding="utf-8")
        if obs["repositories"]:
            drift = compare(snap, obs)
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(drift, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(drift["counts"], sort_keys=True))
            return 0 if obs["complete"] and drift["all_pins_current_in_supplied_observation"] else 2
        print("SOURCE_OBSERVATION_BLOCKED: no HEAD data", file=sys.stderr)
        return 2
    except (ValueError, KeyError, TypeError, OSError) as exc:
        # Never echo credential content or network response bodies.
        print("SOURCE_OBSERVATION_INVALID: " + type(exc).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
