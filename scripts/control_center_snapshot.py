#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pipeline_metrics import finite_nonnegative, recorded_shadow_counts, SHADOW_COUNT_FIELDS
import delta_calibration
import agent_operations_studio_v60i


def resolve_agent_operations_path(explicit: str, history_file: Path) -> Path | None:
    if explicit:
        path = Path(explicit)
        return path if path.is_file() else None
    sibling = history_file.parent / "agent-operations.jsonl"
    return sibling if sibling.is_file() else None


def read_history(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            rows.append(item)
    return rows


def percentile(values: list[float], percent: float) -> float | None:
    clean = sorted(n for v in values if (n:=finite_nonnegative(v)) is not None)
    if not clean:
        return None
    if len(clean) == 1:
        return round(clean[0], 3)
    position = (len(clean) - 1) * percent
    lower = int(position)
    upper = min(len(clean) - 1, lower + 1)
    weight = position - lower
    return round(clean[lower] * (1 - weight) + clean[upper] * weight, 3)


def history_shadow_counts(item: dict[str, Any]) -> dict[str, int] | None:
    # Prefer the source sidecar for legacy metrics; historical default zeroes
    # are ambiguous and cannot be promoted to recorded observations.
    metrics=item.get("pipeline_metrics")
    metrics=metrics if isinstance(metrics,dict) else {}
    flags = [source["shadow_full"] for source in (item, metrics) if "shadow_full" in source]
    if not flags or any(flag is not True for flag in flags):
        return None
    # An explicitly present malformed sidecar never falls back to derived counts.
    if "shadow_calibration" in item:
        return recorded_shadow_counts(item["shadow_calibration"])
    if metrics.get("schema_version") == 4 and metrics.get("shadow_evidence_recorded") is True:
        snapshot={"schema_version":2,"shadow_full":True,"divergences":[],
                  **{k:metrics.get("shadow_"+k) for k in SHADOW_COUNT_FIELDS}}
        return recorded_shadow_counts(snapshot)
    return None


def adaptive_history_metrics(history: list[dict[str, Any]]) -> dict[str, Any]:
    planner_ms: list[float] = []
    total_seconds: list[float] = []
    wall_seconds: list[float] = []
    runtime_seconds: list[float] = []
    quality_seconds: list[float] = []
    lane_wall: dict[str, list[float]] = {}
    avd_hits = avd_observed = maestro_hits = maestro_observed = 0
    shadow_runs = shadow_false_negatives = shadow_missed_warnings = 0
    shadow_over_selections = 0
    budget_exceeded_runs = budget_observed_runs = shadow_requested_runs = 0
    learning_applied_runs = 0

    for item in history:
        if not isinstance(item, dict):
            continue
        metrics = item.get("pipeline_metrics")
        metrics = metrics if isinstance(metrics, dict) else {}
        for key, target in (
            ("planner_ms", planner_ms),
            ("total_observed_seconds", total_seconds),
            ("wall_clock_seconds", wall_seconds),
            ("runtime_seconds", runtime_seconds),
            ("quality_seconds", quality_seconds),
        ):
            value = finite_nonnegative(metrics.get(key))
            # Legacy producer silently supplied zero for absent evidence.
            if (key != "wall_clock_seconds" and value == 0 and metrics.get("schema_version") != 4
                and not (key == "quality_seconds" and metrics.get("build_cache_hit") is True)):
                continue
            if value is not None:
                target.append(value)

        lane = str(
            item.get("analysis_lane")
            or metrics.get("lane")
            or "UNKNOWN"
        ).strip() or "UNKNOWN"
        wall = finite_nonnegative(metrics.get("wall_clock_seconds"))
        if wall is not None:
            lane_wall.setdefault(lane, []).append(wall)

        avd = metrics.get("avd_cache_hit")
        if isinstance(avd, bool):
            avd_observed += 1
            avd_hits += int(avd)
        maestro = metrics.get("maestro_cache_hit")
        if isinstance(maestro, bool):
            maestro_observed += 1
            maestro_hits += int(maestro)
        shadow_requested_runs += int(metrics.get("shadow_full") is True or item.get("shadow_full") is True)
        counts=history_shadow_counts(item)
        if counts is not None:
            shadow_runs += 1
            shadow_false_negatives += counts["false_negative_count"]
            shadow_missed_warnings += counts["missed_warning_count"]
            shadow_over_selections += counts["over_selection_count"]
        if isinstance(metrics.get("budget_exceeded"),bool) and (
            finite_nonnegative(metrics.get("wall_clock_seconds")) is not None
            and (finite_nonnegative(metrics.get("verification_budget_seconds")) or 0)>0
        ):
            budget_observed_runs += 1
            budget_exceeded_runs += int(metrics["budget_exceeded"])
        learning_count=metrics.get("learning_applied_lab_count")
        learning_applied_runs += int(type(learning_count) is int and learning_count > 0)

    lane_metrics = {
        lane: {
            "sample_count": len(values),
            "wall_clock_seconds": {
                "p50": percentile(values, 0.50),
                "p95": percentile(values, 0.95),
            },
        }
        for lane, values in sorted(lane_wall.items())
    }

    return {
        "sample_count": len(total_seconds),
        "planner_ms": {
            "p50": percentile(planner_ms, 0.50),
            "p95": percentile(planner_ms, 0.95),
        },
        "total_seconds": {
            "p50": percentile(total_seconds, 0.50),
            "p95": percentile(total_seconds, 0.95),
        },
        "wall_clock_seconds": {
            "p50": percentile(wall_seconds, 0.50),
            "p95": percentile(wall_seconds, 0.95),
        },
        "runtime_seconds": {
            "p50": percentile(runtime_seconds, 0.50),
            "p95": percentile(runtime_seconds, 0.95),
        },
        "quality_seconds": {
            "p50": percentile(quality_seconds, 0.50),
            "p95": percentile(quality_seconds, 0.95),
        },
        "lane_metrics": lane_metrics,
        "avd_cache_hit_ratio": (
            round(avd_hits / avd_observed, 4) if avd_observed else None
        ),
        "maestro_cache_hit_ratio": (
            round(maestro_hits / maestro_observed, 4)
            if maestro_observed
            else None
        ),
        "shadow_requested_runs": shadow_requested_runs,
        "shadow_runs": shadow_runs,
        "shadow_false_negatives": shadow_false_negatives if shadow_runs else None,
        "shadow_missed_warnings": shadow_missed_warnings if shadow_runs else None,
        "shadow_over_selections": shadow_over_selections if shadow_runs else None,
        "budget_observed_runs": budget_observed_runs,
        "budget_exceeded_runs": budget_exceeded_runs if budget_observed_runs else None,
        "learning_applied_runs": learning_applied_runs,
    }


def build_snapshot(
    watchlist: dict[str, Any],
    history: list[dict[str, Any]],
    agent_operations_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    configured = {
        str(item.get("repository")): item
        for item in watchlist.get("repositories", [])
        if isinstance(item, dict) and item.get("enabled", True)
    }

    latest: dict[str, dict[str, Any]] = {}
    latest_release: dict[str, dict[str, Any]] = {}
    latest_certification: dict[str, dict[str, Any]] = {}
    for item in history:
        repository = str(item.get("repository", "")).strip()
        if not repository:
            continue
        current = latest.get(repository)
        if current is None or str(item.get("recorded_at", "")) >= str(
            current.get("recorded_at", "")
        ):
            latest[repository] = item
        certification_status = str(item.get("certification_status", "")).strip()
        if certification_status in {"CERTIFIED", "BLOCKED", "NOT_CERTIFIED"}:
            previous_certification = latest_certification.get(repository)
            if previous_certification is None or str(item.get("recorded_at", "")) >= str(
                previous_certification.get("recorded_at", "")
            ):
                latest_certification[repository] = item

        release = item.get("release")
        if isinstance(release, dict) and release.get("artifact_url"):
            previous_release = latest_release.get(repository)
            if previous_release is None or str(item.get("recorded_at", "")) >= str(
                previous_release.get("recorded_at", "")
            ):
                latest_release[repository] = item

    repositories = sorted(set(configured) | set(latest))
    projects: list[dict[str, Any]] = []
    for repository in repositories:
        config = configured.get(repository, {})
        result = latest.get(repository, {})
        certification_result = latest_certification.get(repository, {})
        raw_certification_status = certification_result.get(
            "certification_status", "NOT_REQUESTED"
        )
        certified_sha = str(certification_result.get("resolved_sha", ""))
        latest_sha = str(result.get("resolved_sha", ""))
        if raw_certification_status == "CERTIFIED":
            certification_display_status = (
                "CERTIFIED_CURRENT"
                if certified_sha and latest_sha and certified_sha == latest_sha
                else "CERTIFIED_STALE"
            )
        else:
            certification_display_status = raw_certification_status

        projects.append(
            {
                "repository": repository,
                "key": config.get("key", result.get("history_key", "")),
                "engine": config.get("engine", result.get("engine", "unknown")),
                "ref": config.get("ref", result.get("ref", "main")),
                "enabled": bool(config.get("enabled", True)),
                "resolved_sha": result.get("resolved_sha", ""),
                "result": result.get("result", "NOT_RUN"),
                "maestro": result.get("maestro", "—"),
                "visual_qa": result.get("visual_qa", "—"),
                "visual_regression": result.get("visual_regression", "—"),
                "visual_journey": result.get("visual_journey", "—"),
                "interaction_crawl": result.get("interaction_crawl", "—"),
                "system_lab": result.get("system_lab", "—"),
                "network_lab": result.get("network_lab", "—"),
                "persistence_lab": result.get("persistence_lab", "—"),
                "configuration_lab": result.get("configuration_lab", "—"),
                "resource_pressure_lab": result.get("resource_pressure_lab", "—"),
                "background_lab": result.get("background_lab", "—"),
                "storage_lab": result.get("storage_lab", "—"),
                "upgrade_lab": result.get("upgrade_lab", "—"),
                "performance_lab": result.get("performance_lab", "—"),
                "performance": result.get("performance", {}),
                "applab_version": result.get("applab_version", ""),
                "analysis_mode": result.get("analysis_mode", "full"),
                "analysis_lane": result.get("analysis_lane", "FULL_RUNTIME"),
                "risk_score": result.get("risk_score"),
                "confidence": result.get("confidence"),
                "shadow_full": result.get("shadow_full") is True,
                "pipeline_metrics": result.get("pipeline_metrics", {}),
                "shadow_calibration": result.get("shadow_calibration", {}),
                "failure_intelligence": result.get("failure_intelligence", {}),
                "flaky_detection": result.get("flaky_detection", {}),
                "release_readiness": result.get("release_readiness", {}),
                "project_state": result.get("project_state", {}),
                "playbook": result.get("playbook", {}),
                "learning_profile": result.get("learning_profile", {}),
                "learning_applied_labs": result.get("learning_applied_labs", []),
                "verification_budget_seconds": result.get("verification_budget_seconds"),
                "budget_pressure": bool(result.get("budget_pressure", False)),
                "certification_status": raw_certification_status,
                "certification_display_status": certification_display_status,
                "certification": certification_result.get("certification", {}),
                "certified_sha": certified_sha,
                "recorded_at": result.get("recorded_at", ""),
                "watcher_run_id": result.get("watcher_run_id", ""),
                "watcher_run_url": result.get("watcher_run_url", ""),
                "release": result.get("release", {}) or latest_release.get(repository, {}).get("release", {}),
            }
        )

    pass_count = sum(1 for item in projects if item["result"] == "PASS")
    fail_count = sum(1 for item in projects if item["result"] == "FAIL")
    not_run_count = len(projects) - pass_count - fail_count
    certified_count = sum(
        1 for item in projects if item["certification_status"] == "CERTIFIED"
    )
    certified_current_count = sum(
        1 for item in projects if item["certification_display_status"] == "CERTIFIED_CURRENT"
    )
    certified_stale_count = sum(
        1 for item in projects if item["certification_display_status"] == "CERTIFIED_STALE"
    )
    certification_blocked_count = sum(
        1 for item in projects if item["certification_status"] == "BLOCKED"
    )
    not_certified_count = sum(
        1 for item in projects if item["certification_status"] == "NOT_CERTIFIED"
    )
    lane_counts = {
        lane: sum(1 for item in projects if item.get("analysis_lane") == lane)
        for lane in ("NO_RUNTIME_CHANGE", "STATIC_ONLY", "FAST_RUNTIME", "FULL_RUNTIME", "CERTIFICATION")
    }
    shadow_counts = [counts for result in latest.values() if (counts:=history_shadow_counts(result)) is not None]
    shadow_runs = len(shadow_counts)
    shadow_false_negatives = sum(counts["false_negative_count"] for counts in shadow_counts) if shadow_runs else None
    retryable_failures = sum(
        1 for item in projects
        if bool((item.get("failure_intelligence") or {}).get("retryable", False))
    )
    flaky_suspects = sum(
        1 for item in projects
        if bool((item.get("flaky_detection") or {}).get("suspected", False))
    )
    release_ready = sum(
        1 for item in projects
        if str((item.get("release_readiness") or {}).get("status", "")) == "RELEASE_READY"
    )

    recent = sorted(
        (
            {
                key: value
                for key, value in item.items()
                if key
                in {
                    "recorded_at",
                    "repository",
                    "resolved_sha",
                    "result",
                    "engine",
                    "maestro",
                    "visual_qa",
                    "visual_regression",
                    "visual_journey",
                    "interaction_crawl",
                    "system_lab",
                    "network_lab",
                    "persistence_lab",
                    "configuration_lab",
                    "resource_pressure_lab",
                    "background_lab",
                    "storage_lab",
                    "upgrade_lab",
                    "performance_lab",
                    "performance",
                    "watcher_run_id",
                    "watcher_run_url",
                    "applab_version",
                    "analysis_mode",
                    "analysis_lane",
                    "risk_score",
                    "confidence",
                    "shadow_full",
                    "pipeline_metrics",
                    "shadow_calibration",
                    "failure_intelligence",
                    "flaky_detection",
                    "release_readiness",
                    "project_state",
                    "playbook",
                    "learning_profile",
                    "learning_applied_labs",
                    "verification_budget_seconds",
                    "budget_pressure",
                    "certification_status",
                    "certification",
                    "release",
                }
            }
            for item in history
        ),
        key=lambda item: str(item.get("recorded_at", "")),
        reverse=True,
    )[:50]

    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "projects": len(projects),
            "pass": pass_count,
            "fail": fail_count,
            "not_run": not_run_count,
            "certified": certified_count,
            "certified_current": certified_current_count,
            "certified_stale": certified_stale_count,
            "certification_blocked": certification_blocked_count,
            "not_certified": not_certified_count,
            "lanes": lane_counts,
            "shadow_runs": shadow_runs,
            "shadow_false_negatives": shadow_false_negatives,
            "retryable_failures": retryable_failures,
            "flaky_suspects": flaky_suspects,
            "release_ready": release_ready,
            "adaptive_metrics": adaptive_history_metrics(history),
            "delta_calibration": delta_calibration.build_report(history),
        },
        "projects": projects,
        "recent": recent,
        "agent_operations": agent_operations_studio_v60i.build_agent_operations(
            agent_operations_records or []
        ),
    }


def self_test() -> None:
    adaptive = adaptive_history_metrics(
        [
            {
                "analysis_lane": "FAST_RUNTIME",
                "pipeline_metrics": {
                    "planner_ms": 100,
                    "total_observed_seconds": 4.0,
                    "wall_clock_seconds": 10.0,
                    "runtime_seconds": 3.0,
                    "quality_seconds": 0.9,
                    "schema_version": 4,
                    "shadow_full": True,
                    "shadow_evidence_recorded": True,
                    "shadow_missing_baseline_count": 0,
                    "shadow_false_negative_count": 0,
                    "shadow_missed_warning_count": 1,
                    "shadow_over_selection_count": 2,
                },
            },
            {
                "analysis_lane": "FAST_RUNTIME",
                "pipeline_metrics": {
                    "planner_ms": 120,
                    "total_observed_seconds": 5.0,
                    "wall_clock_seconds": 20.0,
                    "runtime_seconds": 4.0,
                    "quality_seconds": 0.88,
                },
            },
        ]
    )
    assert adaptive["wall_clock_seconds"]["p50"] == 15.0
    assert adaptive["lane_metrics"]["FAST_RUNTIME"]["sample_count"] == 2
    assert adaptive["shadow_missed_warnings"] == 1
    assert adaptive["shadow_runs"]==1
    from pipeline_metrics import summarize
    unknown=adaptive_history_metrics([{"pipeline_metrics":summarize({"shadow_full":True})}])
    assert unknown["sample_count"]==0 and unknown["runtime_seconds"]["p95"] is None
    assert unknown["shadow_requested_runs"]==1 and unknown["shadow_runs"]==0
    assert unknown["shadow_false_negatives"] is None and unknown["budget_exceeded_runs"] is None
    legacy=adaptive_history_metrics([{"pipeline_metrics":{"schema_version":3,
        "shadow_full":True,"shadow_false_negative_count":0,"runtime_seconds":0,"total_observed_seconds":0}}])
    assert legacy["sample_count"]==0 and legacy["runtime_seconds"]["p95"] is None
    assert legacy["shadow_false_negatives"] is None
    measured=adaptive_history_metrics([{"pipeline_metrics":summarize({"planner_ms":0},
        runtime={"runtime_seconds":0})}])
    assert measured["sample_count"]==1 and measured["runtime_seconds"]["p95"]==0
    malformed=adaptive_history_metrics([{"shadow_full":True,"shadow_calibration":{"schema_version":2},
        "pipeline_metrics":{"schema_version":4,"shadow_full":True,"shadow_evidence_recorded":True,
        **{"shadow_"+k:0 for k in SHADOW_COUNT_FIELDS}}}])
    assert malformed["shadow_runs"]==0 and malformed["shadow_false_negatives"] is None
    for bad_sidecar in (None, False, 0, [], {}, ""):
        bad=adaptive_history_metrics([{"shadow_full":True,"shadow_calibration":bad_sidecar,
            "pipeline_metrics":{"schema_version":4,"shadow_full":True,"shadow_evidence_recorded":True,
            **{"shadow_"+k:0 for k in SHADOW_COUNT_FIELDS}}}])
        assert bad["shadow_runs"]==0 and bad["shadow_false_negatives"] is None
    valid_record={"repository":"owner/test","result":"PASS","recorded_at":"2026-01-01T00:00:00Z",
        "pipeline_metrics":{"schema_version":4,"shadow_full":True,"shadow_evidence_recorded":True,
        **{"shadow_"+k:0 for k in SHADOW_COUNT_FIELDS}}}
    for variant, expected in ((valid_record,0),({**valid_record,"shadow_calibration":None},None),
        ({**valid_record,"shadow_full":False},None),({**valid_record,"shadow_full":"true"},None)):
        assert adaptive_history_metrics([variant])["shadow_false_negatives"]==expected
        assert build_snapshot({"repositories":[]},[variant])["summary"]["shadow_false_negatives"]==expected
    raw_only={"repository":"owner/test","result":"PASS","recorded_at":"2026-01-01T00:00:00Z",
        "shadow_full":True,"shadow_calibration":{"schema_version":2,"shadow_full":True,"divergences":[],
        **{k:0 for k in SHADOW_COUNT_FIELDS}}}
    assert adaptive_history_metrics([raw_only])["shadow_runs"]==1
    assert build_snapshot({"repositories":[]},[raw_only])["summary"]["shadow_false_negatives"]==0
    assert adaptive_history_metrics([{"pipeline_metrics":{"learning_applied_lab_count":float("nan")}}])["learning_applied_runs"]==0
    cached=adaptive_history_metrics([{"pipeline_metrics":{"schema_version":3,"build_cache_hit":True,"quality_seconds":0}}])
    assert cached["quality_seconds"]["p95"]==0
    assert percentile([True,float("nan"),float("inf"),-1],0.95) is None
    json.dumps(unknown,allow_nan=False)

    watchlist = {
        "repositories": [
            {
                "key": "one",
                "repository": "owner/one",
                "engine": "flutter",
                "enabled": True,
            },
            {
                "key": "two",
                "repository": "owner/two",
                "engine": "auto",
                "enabled": True,
            },
        ]
    }
    history = [
        {
            "repository": "owner/one",
            "recorded_at": "2026-01-01T00:00:00Z",
            "result": "FAIL",
            "resolved_sha": "old",
        },
        {
            "repository": "owner/one",
            "recorded_at": "2026-01-02T00:00:00Z",
            "result": "PASS",
            "resolved_sha": "full",
            "applab_version": "0.8.0",
            "analysis_mode": "certification",
            "certification_status": "CERTIFIED",
            "certification": {
                "status": "CERTIFIED",
                "certified": True,
                "matrix": [{"api_level": "35", "emulator_profile": "pixel_7_pro"}],
            },
            "release": {"artifact_url": "https://example.test/artifact"},
            "network_lab": "PASS",
            "persistence_lab": "PASS",
            "configuration_lab": "PASS",
            "resource_pressure_lab": "PASS",
            "background_lab": "PASS",
            "storage_lab": "PASS",
            "upgrade_lab": "PASS",
            "performance_lab": "PASS",
            "performance": {
                "startup": {"cold": {"total_time_ms": 850}},
                "memory": {"pss_kb": 123456},
            },
        },
        {
            "repository": "owner/one",
            "recorded_at": "2026-01-03T00:00:00Z",
            "result": "PASS",
            "resolved_sha": "fast",
            "applab_version": "0.8.0",
            "analysis_mode": "fast",
            "network_lab": "SKIPPED",
            "persistence_lab": "SKIPPED",
            "configuration_lab": "PASS",
            "resource_pressure_lab": "SKIPPED",
            "background_lab": "SKIPPED",
            "storage_lab": "SKIPPED",
            "upgrade_lab": "NO_BASELINE",
            "performance_lab": "PASS"
        },
    ]
    snapshot = build_snapshot(watchlist, history)
    assert snapshot["summary"]["projects"] == 2
    assert snapshot["summary"]["pass"] == 1
    assert snapshot["summary"]["fail"] == 0
    assert snapshot["summary"]["not_run"] == 1
    assert snapshot["summary"]["certified"] == 1
    assert snapshot["summary"]["certified_current"] == 0
    assert snapshot["summary"]["certified_stale"] == 1
    assert snapshot["summary"]["certification_blocked"] == 0
    assert snapshot["summary"]["not_certified"] == 0
    assert "lanes" in snapshot["summary"]
    assert "shadow_false_negatives" in snapshot["summary"]
    assert "adaptive_metrics" in snapshot["summary"]
    assert snapshot["summary"]["adaptive_metrics"]["sample_count"] == 0
    assert snapshot["summary"]["delta_calibration"]["state"] == "COLLECTING"
    assert snapshot["summary"]["delta_calibration"]["coverage_reduction_enabled"] is False
    first = next(
        item for item in snapshot["projects"] if item["repository"] == "owner/one"
    )
    assert first["resolved_sha"] == "fast"
    assert first["analysis_mode"] == "fast"
    assert first["certification_status"] == "CERTIFIED"
    assert first["certification_display_status"] == "CERTIFIED_STALE"
    assert first["certified_sha"] == "full"
    assert first["release"]["artifact_url"] == "https://example.test/artifact"
    assert first["network_lab"] == "SKIPPED"
    assert first["persistence_lab"] == "SKIPPED"
    assert first["configuration_lab"] == "PASS"
    assert first["resource_pressure_lab"] == "SKIPPED"
    assert first["background_lab"] == "SKIPPED"
    assert first["storage_lab"] == "SKIPPED"
    assert first["upgrade_lab"] == "NO_BASELINE"
    assert first["performance_lab"] == "PASS"
    assert first["analysis_mode"] == "fast"
    assert first["release"]["artifact_url"] == "https://example.test/artifact"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        history_path = root / "history.jsonl"
        history_path.write_text("", encoding="utf-8")
        assert resolve_agent_operations_path("", history_path) is None
        ledger = root / "agent-operations.jsonl"
        ledger.write_text("{}\n", encoding="utf-8")
        assert resolve_agent_operations_path("", history_path) == ledger
        explicit = root / "explicit.jsonl"
        explicit.write_text("{}\n", encoding="utf-8")
        assert resolve_agent_operations_path(str(explicit), history_path) == explicit

    print("AppLab Control Center snapshot self-test PASS")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--watchlist")
    parser.add_argument("--history-file")
    parser.add_argument("--agent-operations-file", default="")
    parser.add_argument("--output")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return 0
    if not args.watchlist or not args.history_file or not args.output:
        raise SystemExit("--watchlist, --history-file and --output are required")

    watchlist = json.loads(Path(args.watchlist).read_text(encoding="utf-8"))
    history_path = Path(args.history_file)
    agent_path = resolve_agent_operations_path(args.agent_operations_file, history_path)
    agent_records = (
        agent_operations_studio_v60i.read_jsonl(agent_path)
        if agent_path is not None
        else []
    )
    snapshot = build_snapshot(
        watchlist,
        read_history(history_path),
        agent_records,
    )
    Path(args.output).write_text(
        json.dumps(snapshot, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"AppLab Control Center snapshot: "
        f"{snapshot['summary']['projects']} projects"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
