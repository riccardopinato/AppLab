from __future__ import annotations

import json
import math
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


DEFAULT_PATH = Path(
    os.getenv("APPLAB_CONTROL_CENTER_PATH", "/data/control-center.json")
)


# Advisory age for this on-demand projection only; not a certification gate.
MAX_SNAPSHOT_AGE = timedelta(days=7)
MAX_CLOCK_SKEW = timedelta(minutes=5)


def _finite_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("Non-finite snapshot number")
    return parsed


def empty_agent_operations() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "record_type": "AGENTIC_OPERATIONS_STUDIO_V60I",
        "authority": "READ_ONLY_PROJECTION",
        "available": False,
        "summary": {
            "work_items": 0,
            "active": 0,
            "complete": 0,
            "stopped_or_blocked": 0,
            "draft_prs": 0,
            "evidence_records": 0,
        },
        "work_items": [],
        "source_of_truth": "DURABLE_BRAIN_AND_EVIDENCE_RECORDS",
        "merge_authority": "NONE",
        "release_authority": "NONE",
    }


def empty_snapshot(
    status: str = "MISSING", *, generated_at: str = ""
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "generated_at": generated_at,
        "snapshot_status": status,
        "summary": {
            "projects": 0,
            "pass": 0,
            "fail": 0,
            "not_run": 0,
        },
        "projects": [],
        "recent": [],
        "agent_operations": empty_agent_operations(),
        "available": False,
    }


def load_snapshot(
    path: Path | None = None, *, now: datetime | None = None
) -> dict[str, Any]:
    source = path or DEFAULT_PATH
    try:
        payload = json.loads(
            source.read_text(encoding="utf-8"), parse_constant=_finite_float, parse_float=_finite_float
        )
    except FileNotFoundError:
        return empty_snapshot()
    except (OSError, ValueError, RecursionError):
        return empty_snapshot("INVALID")

    if not isinstance(payload, dict) or type(payload.get("schema_version")) is not int:
        return empty_snapshot("INVALID")
    if payload["schema_version"] != 1:
        return empty_snapshot("INVALID")

    generated_at = payload.get("generated_at")
    try:
        timestamp = datetime.fromisoformat(generated_at)
    except (TypeError, ValueError):
        return empty_snapshot("INVALID")
    if timestamp.tzinfo is None:
        return empty_snapshot("INVALID")
    projects = payload.get("projects")
    recent = payload.get("recent")
    summary = payload.get("summary")
    agent_operations = payload.get("agent_operations", empty_agent_operations())
    if (
        not isinstance(projects, list)
        or not all(isinstance(item, dict) for item in projects)
        or not isinstance(recent, list)
        or not all(isinstance(item, dict) for item in recent)
        or not isinstance(summary, dict)
        or not isinstance(agent_operations, dict)
    ):
        return empty_snapshot("INVALID")

    # Validate aggregation against the entire source list before truncating the
    # read-only projection. A contradictory snapshot is never shown as CURRENT.
    pass_count = sum(item.get("result") == "PASS" for item in projects)
    fail_count = sum(item.get("result") == "FAIL" for item in projects)
    expected_summary = {
        "projects": len(projects),
        "pass": pass_count,
        "fail": fail_count,
        "not_run": len(projects) - pass_count - fail_count,
    }
    normalized_summary = dict(summary)
    for name, expected in expected_summary.items():
        value = summary.get(name, expected)
        if type(value) is not int or value != expected:
            return empty_snapshot("INVALID")
        normalized_summary[name] = value

    age = (now or datetime.now(timezone.utc)) - timestamp
    if age < -MAX_CLOCK_SKEW:
        return empty_snapshot("INVALID")
    if age > MAX_SNAPSHOT_AGE:
        return empty_snapshot("STALE", generated_at=generated_at)

    return {
        "schema_version": 1,
        "generated_at": generated_at,
        "snapshot_status": "CURRENT",
        "summary": normalized_summary,
        "projects": projects[:100],
        "recent": recent[:100],
        "agent_operations": agent_operations,
        "available": True,
    }
