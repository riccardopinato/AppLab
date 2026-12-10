"""Fail-closed, source-only inventory checker for all accessible App Factory repos.
This is never an independent Store release, account, device or legal verifier.
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "integration/store-readiness/portfolio/apps.json"
TARGETS = {
    "ON_MAIN_DECLARATION",
    "MAIN_MANIFEST_IN_APPLAB_SNAPSHOT",
    "OPEN_PR_NOT_ON_MAIN",
    "STAGING_ON_MAIN",
    "STAGING_PR_NOT_ON_MAIN",
}
REPO = re.compile(r"^riccardopinato/[A-Za-z0-9._-]+$")
SHA = re.compile(r"^[0-9a-f]{40}$")


def validate():
    data = json.loads(P.read_text(encoding="utf-8"))
    rows = data.get("app_records", [])
    excluded = data.get("excluded_repositories", [])
    if (
        data.get("schema_version") != 1
        or data.get("authority") != "SOURCE_ONLY_ADVISORY"
        or data.get("release_authority") != "NONE"
        or data.get("play_submission_actions_enabled") is not False
    ):
        raise ValueError("Portfolio must remain advisory / no release authority")
    if len(rows) != 30 or len(excluded) != 14:
        raise ValueError("Incomplete or duplicated portfolio census")
    repos = [r["repository"] for r in rows] + [e["repository"] for e in excluded]
    if len(set(repos)) != 44 or any(not REPO.fullmatch(r) for r in repos):
        raise ValueError("Duplicated or malformed repository")
    for row in rows:
        repo = row["repository"]
        state = row.get("release_kit")
        pr = row.get("proposal_pr")
        main_sha = row.get("source_main_sha", "")
        if not SHA.fullmatch(main_sha):
            raise ValueError("Missing source main SHA: " + repo)
        if (
            state not in TARGETS
            or row.get("store_certified") is not False
            or row.get("release_authorized") is not False
            or type(row.get("release_hold")) is not bool
        ):
            raise ValueError("False authority: " + repo)
        if state == "ON_MAIN_DECLARATION":
            if pr is not None or row.get("proposal_pr_state") is not None:
                raise ValueError("Legacy source declaration altered: " + repo)
            if row.get("manifest_blob_sha") is not None:
                raise ValueError("Duplicate manifest identity: " + repo)
            continue
        if type(pr) is not int or pr <= 0:
            raise ValueError("Missing provenance PR: " + repo)
        status = row.get("proposal_pr_state")
        if state in ("MAIN_MANIFEST_IN_APPLAB_SNAPSHOT", "STAGING_ON_MAIN"):
            if status != "MERGED":
                raise ValueError("Main state requires merged proposal: " + repo)
        elif status != "OPEN":
            raise ValueError("Open PR state must be explicit: " + repo)
        if state in ("STAGING_PR_NOT_ON_MAIN", "STAGING_ON_MAIN"):
            if row.get("application_id") is not None or row.get("manifest_blob_sha") is not None:
                raise ValueError("Staging cannot invent an Android identity: " + repo)
            if state == "STAGING_ON_MAIN":
                if (not SHA.fullmatch(row.get("staging_blob_sha", ""))
                        or not SHA.fullmatch(row.get("staging_source_sha", ""))):
                    raise ValueError("Merged staging must pin original staging Git blob/source: " + repo)
            elif row.get("staging_blob_sha") is not None:
                raise ValueError("Unmerged staging cannot claim main Git blob: " + repo)
        elif row.get("staging_blob_sha") is not None:
            raise ValueError("Release Kit source must not carry a staging blob: " + repo)
        elif not isinstance(row.get("application_id"), str) or not row["application_id"]:
            raise ValueError("Android release identity missing: " + repo)
        if state == "MAIN_MANIFEST_IN_APPLAB_SNAPSHOT":
            if not SHA.fullmatch(row.get("manifest_blob_sha", "")):
                raise ValueError("Merged manifest must pin Git blob identity: " + repo)
        elif row.get("manifest_blob_sha") is not None:
            raise ValueError("Unmerged manifest cannot claim main blob: " + repo)
    world = next(r for r in rows if r["repository"] == "riccardopinato/World-Days")
    if world["release_hold"] is not True:
        raise ValueError("World Days owner hold lost")
    framelab = [r for r in rows if r.get("application_id") == "com.framelab.framelab"]
    if (len(framelab) != 1
            or framelab[0]["repository"] != "riccardopinato/FrameLab-Google-AI-Studio"
            or "IDENTITY_COLLISION" in str(framelab[0]["owner_blockers"])
            or "riccardopinato/app-fotografia" in repos):
        raise ValueError("Canonical FrameLab repository must be unique")
    fixed = json.loads((ROOT / "integration/store-readiness/apps.json").read_text(encoding="utf-8"))
    by_repo = {a["repository"]: a for a in fixed["apps"]}
    declared = {r["repository"] for r in rows
                if r["release_kit"] in ("ON_MAIN_DECLARATION", "MAIN_MANIFEST_IN_APPLAB_SNAPSHOT")}
    if set(by_repo) != declared or len(by_repo) != 24:
        raise ValueError("AppLab detailed snapshot cohort drift")
    for row in rows:
        if row["release_kit"] == "MAIN_MANIFEST_IN_APPLAB_SNAPSHOT":
            pinned = by_repo[row["repository"]]
            if (pinned.get("source_sha") != row["source_main_sha"]
                    or pinned.get("manifest_blob_sha") != row["manifest_blob_sha"]):
                raise ValueError("Snapshot and portfolio immutable pin mismatch: " + row["repository"])
    return len(rows), len(excluded)


if __name__ == "__main__":
    try:
        apps, infra = validate()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("PLAY_PORTFOLIO_INVALID:", exc, file=sys.stderr)
        raise SystemExit(2)
    print(f"Advisory: {apps} apps, {infra} non-app repos; Play ready claims = 0")
