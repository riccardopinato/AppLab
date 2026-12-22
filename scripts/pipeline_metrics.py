#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def read_json(path: str) -> dict[str, Any]:
    if not path or not Path(path).is_file():
        return {}
    try:
        value=json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError):
        return {}
    return value if isinstance(value,dict) else {}

def as_bool(value: str) -> bool | None:
    raw=str(value or "").strip().lower()
    if raw in {"true","1","yes"}: return True
    if raw in {"false","0","no"}: return False
    return None

def parse_started_at(value:str)->datetime|None:
    raw=str(value or "").strip()
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z","+00:00"))
    except ValueError:
        return None

def finite_nonnegative(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) and number >= 0 else None


SHADOW_COUNT_FIELDS = (
    "false_negative_count", "missed_warning_count",
    "missing_baseline_count", "over_selection_count",
)


def recorded_shadow_counts(value: Any) -> dict[str, int] | None:
    # Shape-valid recorded evidence, not independent runtime certification.
    if not isinstance(value, dict) or value.get("schema_version") != 2:
        return None
    if value.get("shadow_full") is not True or not isinstance(value.get("divergences"), list):
        return None
    if any(type(value.get(k)) is not int or value[k] < 0 for k in SHADOW_COUNT_FIELDS):
        return None
    return {k: value[k] for k in SHADOW_COUNT_FIELDS}


def summarize(plan:dict,quality:dict|None=None,shadow:dict|None=None,runtime:dict|None=None,
              avd_cache_hit:bool|None=None,maestro_cache_hit:bool|None=None,
              workflow_started_at:str="", execution:dict|None=None)->dict:
    q=quality or {}; s=shadow or {}; r=runtime or {}; e=execution or {}
    effective_runtime=(e.get("effective_runtime") or {}) if isinstance(e.get("effective_runtime"),dict) else {}
    build_cache=(e.get("build_cache") or {}) if isinstance(e.get("build_cache"),dict) else {}
    build_cache_applicable=(
        build_cache.get("applicable")
        if isinstance(build_cache.get("applicable"), bool)
        else None
    )
    build_cache_hit=(
        build_cache.get("hit")
        if build_cache_applicable is not False and "hit" in build_cache
        else None
    )
    # Report coverage gaps without changing FAST/FULL or trusted runtime authority.
    selection=plan.get("journey_selection")
    selection=selection if isinstance(selection,dict) else {}
    raw_unmatched=selection.get("unmatched_paths")
    raw_unmatched=raw_unmatched if isinstance(raw_unmatched,list) else []
    unmatched=[value for value in raw_unmatched if isinstance(value,str)][:100]
    selected=plan.get("selected_journeys")
    selected=selected if isinstance(selected,list) else []
    raw_timings=q.get("timings")
    raw_timings=raw_timings if isinstance(raw_timings,dict) else {}
    producer_timings={k:number for k,v in raw_timings.items()
                      if (number:=finite_nonnegative(v)) is not None}
    shadow_counts=recorded_shadow_counts(s) if plan.get("shadow_full") is True else None
    cached_quality_timings_ignored=bool(build_cache_hit is True and producer_timings)
    timings={} if build_cache_hit is True else producer_timings
    runtime_seconds=finite_nonnegative(r.get("runtime_seconds"))
    quality_seconds=0.0 if build_cache_hit is True else (finite_nonnegative(sum(timings.values())) if timings else None)
    planner_ms=finite_nonnegative(plan.get("planner_ms"))
    planner_seconds=planner_ms/1000.0 if planner_ms is not None else None
    observed_parts=[v for v in (planner_seconds,quality_seconds,runtime_seconds) if v is not None]
    raw_observed=finite_nonnegative(sum(observed_parts)) if observed_parts else None
    observed=round(raw_observed,3) if raw_observed is not None else None
    started=parse_started_at(workflow_started_at)
    wall_clock_seconds=None
    setup_overhead_seconds=None
    if started is not None:
        now=datetime.now(timezone.utc)
        if started.tzinfo is None:
            started=started.replace(tzinfo=timezone.utc)
        wall_clock_seconds=round(max(0.0,(now-started).total_seconds()),3)
        if len(observed_parts)==3 and observed is not None:
            setup_overhead_seconds=round(max(0.0,wall_clock_seconds-observed),3)
    budget_raw=plan.get("verification_budget_seconds")
    budget_seconds=finite_nonnegative(budget_raw) or None
    budget_exceeded=(
        wall_clock_seconds>budget_seconds if wall_clock_seconds is not None and budget_seconds is not None else None
    )
    ratio=finite_nonnegative(wall_clock_seconds/budget_seconds) if wall_clock_seconds is not None and budget_seconds is not None else None
    budget_ratio=round(ratio,4) if ratio is not None else None
    return {
      "schema_version":4,
      "planner_ms":planner_ms,
      "lane":plan.get("lane"),
      "risk_score":plan.get("risk_score"),
      "confidence":plan.get("confidence"),
      "changed_file_count":len(plan.get("changed_files",[])),
      "impacted_file_count":len(plan.get("impacted_files",[])),
      "selected_lab_count":sum(bool(v) for v in plan.get("selected_labs",{}).values()),
      "journey_selection_state":selection.get("state"),
      "journey_catalog_count":selection.get("catalog_count"),
      "journey_selected_count":len(selected),
      "journey_unmatched_path_count":len(unmatched),
      "journey_unmatched_paths":unmatched[:25],
      "journey_enforcement_eligible":selection.get("enforcement_eligible") is True,
      "shadow_full":plan.get("shadow_full") is True,
      "shadow_evidence_recorded":shadow_counts is not None,
      "shadow_divergence_count":len(s["divergences"]) if shadow_counts is not None else None,
      **{"shadow_"+field: shadow_counts[field] if shadow_counts is not None else None
         for field in SHADOW_COUNT_FIELDS},
      "predicted_selection_ratio":finite_nonnegative(s.get("predicted_selection_ratio")) if shadow_counts is not None else None,
      "timings":timings,
      "runtime_seconds":round(runtime_seconds,3) if runtime_seconds is not None else None,
      "quality_seconds":round(quality_seconds,3) if quality_seconds is not None else None,
      "observed_component_count":len(observed_parts),
      "total_observed_seconds":observed,
      "wall_clock_seconds":wall_clock_seconds,
      "setup_overhead_seconds":setup_overhead_seconds,
      "verification_budget_seconds":budget_seconds,
      "budget_exceeded":budget_exceeded,
      "budget_ratio":budget_ratio,
      "historical_lane_p95_seconds":plan.get("historical_lane_p95_seconds"),
      "budget_pressure":bool(plan.get("budget_pressure",False)),
      "learning_applied_lab_count":len(plan.get("learning_applied_labs",[]) or []),
      "avd_cache_hit":avd_cache_hit,
      "maestro_cache_hit":maestro_cache_hit,
      "build_cache_applicable":build_cache_applicable,
      "build_cache_hit":build_cache_hit,
      "build_cache_reason":build_cache.get("reason"),
      "cached_quality_timings_ignored":cached_quality_timings_ignored,
      "execution_key":e.get("execution_key"),
      "execution_lane":effective_runtime.get("lane") or e.get("lane"),
      "execution_mode":effective_runtime.get("mode") or e.get("mode"),
      "execution_fallback_full":bool(effective_runtime.get("fallback_full",False)),
      "build_once_verify_many":bool((e.get("dag") or {}).get("build_once_verify_many",False)) if isinstance(e.get("dag"),dict) else False,
    }

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--plan"); ap.add_argument("--quality",default=""); ap.add_argument("--shadow",default="")
    ap.add_argument("--runtime-timing",default=""); ap.add_argument("--avd-cache-hit",default="")
    ap.add_argument("--maestro-cache-hit",default=""); ap.add_argument("--workflow-started-at",default="")
    ap.add_argument("--execution-plan",default="")
    ap.add_argument("--output"); ap.add_argument("--self-test",action="store_true")
    a=ap.parse_args()
    if a.self_test:
        x=summarize({"selected_labs":{},"changed_files":[],"planner_ms":1000},{"timings":{"build_seconds":2}},runtime={"runtime_seconds":3})
        assert x["selected_lab_count"]==0 and x["total_observed_seconds"]==6.0
        assert x["wall_clock_seconds"] is None
        z=summarize(
            {"selected_labs":{}},
            quality={"timings":{"build_seconds":17,"unit_tests_seconds":3}},
            execution={"execution_key":"abc","lane":"FAST_RUNTIME","build_cache":{"hit":True},"dag":{"build_once_verify_many":True}},
        )
        assert z["build_cache_hit"] is True and z["execution_key"]=="abc" and z["build_once_verify_many"]
        assert z["quality_seconds"]==0.0 and z["timings"]=={} and z["cached_quality_timings_ignored"] is True
        overlay=summarize(
            {"selected_labs":{"network":True},"lane":"FULL_RUNTIME"},
            execution={
                "execution_key":"overlay",
                "lane":"FAST_RUNTIME",
                "mode":"fast",
                "effective_runtime":{"lane":"FULL_RUNTIME","mode":"full","fallback_full":True},
            },
        )
        assert overlay["execution_lane"]=="FULL_RUNTIME"
        assert overlay["execution_mode"]=="full"
        assert overlay["execution_fallback_full"] is True
        na=summarize(
            {"selected_labs":{}},
            execution={"execution_key":"na","lane":"STATIC_ONLY","build_cache":{"applicable":False,"hit":None,"reason":"not-applicable"}},
        )
        assert na["build_cache_applicable"] is False
        assert na["build_cache_hit"] is None
        assert na["build_cache_reason"] == "not-applicable"
        y=summarize(
            {"selected_labs":{},"changed_files":[],"verification_budget_seconds":1},
            workflow_started_at="2000-01-01T00:00:00Z",
        )
        assert y["budget_exceeded"] and y["budget_ratio"] is not None
        gaps=summarize(
            {"selected_labs":{}, "selected_journeys":["core-shell"],
             "journey_selection":{"state":"CATALOG_PARTIAL_UNMATCHED",
               "catalog_count":9, "unmatched_paths":[".maestro/applab-smoke.yaml",
               ".maestro/journey/personalization.yaml"], "enforcement_eligible":False}},
        )
        assert gaps["journey_unmatched_path_count"]==2
        assert gaps["journey_unmatched_paths"]==[".maestro/applab-smoke.yaml",
                                                  ".maestro/journey/personalization.yaml"]
        assert gaps["journey_selection_state"]=="CATALOG_PARTIAL_UNMATCHED"
        assert gaps["journey_enforcement_eligible"] is False
        eligible=summarize({"selected_labs":{},"selected_journeys":["core-shell"],
            "journey_selection":{"state":"CATALOG_SELECTED","catalog_count":9,
                                 "unmatched_paths":[],"enforcement_eligible":True}})
        assert eligible["journey_unmatched_path_count"]==0
        assert eligible["journey_enforcement_eligible"] is True
        invalid=summarize({"selected_labs":{},"journey_selection":{"unmatched_paths":"bad"}})
        assert invalid["journey_unmatched_path_count"]==0
        empty=summarize({"selected_labs":{},"shadow_full":True})
        assert empty["shadow_full"] and not empty["shadow_evidence_recorded"]
        assert empty["shadow_false_negative_count"] is None
        assert empty["runtime_seconds"] is None and empty["total_observed_seconds"] is None
        assert empty["budget_exceeded"] is None and empty["planner_ms"] is None
        measured_zero=summarize({"planner_ms":0,"shadow_full":True},
            quality={"timings":{"build_seconds":0}},
            shadow={"schema_version":2,"shadow_full":True,"divergences":[],
                    **{k:0 for k in SHADOW_COUNT_FIELDS}},
            runtime={"runtime_seconds":0})
        assert measured_zero["shadow_evidence_recorded"] and measured_zero["shadow_false_negative_count"]==0
        assert measured_zero["runtime_seconds"]==0 and measured_zero["total_observed_seconds"]==0
        for invalid_value in (True, -1, float("nan"), float("inf"), 10**400, "0"):
            invalid=summarize({"planner_ms":invalid_value},runtime={"runtime_seconds":invalid_value},
                              quality={"timings":{"test_seconds":invalid_value}})
            assert invalid["runtime_seconds"] is None and invalid["total_observed_seconds"] is None
            json.dumps(invalid,allow_nan=False)
        tiny_budget=summarize({"verification_budget_seconds":5e-324},workflow_started_at="2000-01-01T00:00:00Z")
        assert tiny_budget["budget_exceeded"] is True and tiny_budget["budget_ratio"] is None
        json.dumps(tiny_budget,allow_nan=False)
        print("AppLab pipeline metrics self-test PASS"); return 0
    if not a.plan or not a.output: raise SystemExit("--plan and --output are required")
    p=read_json(a.plan); q=read_json(a.quality); s=read_json(a.shadow); r=read_json(a.runtime_timing); e=read_json(a.execution_plan)
    payload=summarize(
        p,q,s,r,as_bool(a.avd_cache_hit),as_bool(a.maestro_cache_hit),a.workflow_started_at,e
    )
    Path(a.output).write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return 0
if __name__=="__main__": raise SystemExit(main())
