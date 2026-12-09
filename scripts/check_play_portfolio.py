"""Read-only inventory checker for all accessible App Factory repositories.

Do not infer Play-ready status or automatically grow the 10-app certified-readiness
dashboard; these are source-bound discovery records, not exact-artifact facts.
"""
from pathlib import Path
import json
import re
import sys
ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "integration/store-readiness/portfolio/apps.json"
TARGETS = {"ON_MAIN_DECLARATION","OPEN_PR_NOT_ON_MAIN","STAGING_PR_NOT_ON_MAIN"}
REPO = re.compile(r"^riccardopinato/[A-Za-z0-9._-]+$")
SHA = re.compile(r"^[0-9a-f]{40}$")

def validate():
    data = json.loads(P.read_text(encoding="utf-8"))
    rows = data.get("app_records", [])
    excluded = data.get("excluded_repositories", [])
    if (data.get("schema_version") != 1
        or data.get("authority") != "SOURCE_ONLY_ADVISORY"
        or data.get("release_authority") != "NONE"
        or data.get("play_submission_actions_enabled") is not False):
        raise ValueError("Portfolio must remain advisory / no release authority")
    if len(rows) < 31 or len(excluded) < 14:
        raise ValueError("Missing portfolio records")
    ids = [r["repository"] for r in rows] + [e["repository"] for e in excluded]
    if len(set(ids)) != len(ids) or any(not REPO.fullmatch(r) for r in ids):
        raise ValueError("Duplicated or malformed repository")
    for row in rows:
        if not SHA.fullmatch(row.get("source_main_sha","")):
            raise ValueError("Missing source main SHA: "+row["repository"])
        if (row.get("release_kit") not in TARGETS or
            row.get("store_certified") is not False or
            row.get("release_authorized") is not False):
            raise ValueError("False authority: "+row["repository"])
        if row["release_kit"] == "STAGING_PR_NOT_ON_MAIN":
            if row.get("application_id") is not None or not row.get("proposal_pr"):
                raise ValueError("Invented Android package or missing stage PR")
        if row["release_kit"] == "ON_MAIN_DECLARATION" and row.get("proposal_pr") is not None:
            raise ValueError("Incorrect base cohort PR")
    world = next(r for r in rows if r["repository"]=="riccardopinato/World-Days")
    if world["release_hold"] is not True:
        raise ValueError("World Days owner hold lost")
    framelab = [r for r in rows if r.get("application_id")=="com.framelab.framelab"]
    if len(framelab) != 2 or any("IDENTITY_COLLISION" not in str(r["owner_blockers"]) for r in framelab):
        raise ValueError("FrameLab duplicate package hazard must stay explicit")
    fixed = json.loads((ROOT / "integration/store-readiness/apps.json").read_text(encoding="utf-8"))
    fixed_ids = {a["repository"] for a in fixed["apps"]}
    declared = {r["repository"] for r in rows if r["release_kit"]=="ON_MAIN_DECLARATION"}
    if fixed_ids != declared:
        raise ValueError("Existing 10-app Release Kit cohort drift")
    return len(rows), len(excluded)

if __name__=="__main__":
    try:
        apps,infra=validate()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("PLAY_PORTFOLIO_INVALID:",exc,file=sys.stderr)
        raise SystemExit(2)
    print(f"Advisory: {apps} apps, {infra} non-app repos; Play ready claims = 0")
