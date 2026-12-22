import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.control_center import MAX_CLOCK_SKEW, MAX_SNAPSHOT_AGE, load_snapshot


NOW = datetime(2026, 9, 24, 12, tzinfo=timezone.utc)


def test_control_center_snapshot(tmp_path: Path) -> None:
    source = tmp_path / "control-center.json"
    source.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": "2026-09-24T12:00:00+00:00",
                "summary": {
                    "projects": 1,
                    "pass": 1,
                    "fail": 0,
                    "not_run": 0,
                    "certified_current": 1,
                    "lanes": {"FULL_RUNTIME": 1},
                    "shadow_false_negatives": 0,
                },
                "projects": [
                    {
                        "repository": "owner/repo",
                        "result": "PASS",
                        "resolved_sha": "abcdef123456",
                    }
                ],
                "recent": [
                    {
                        "repository": "owner/repo",
                        "result": "PASS",
                    }
                ],
                "agent_operations": {
                    "schema_version": 1,
                    "record_type": "AGENTIC_OPERATIONS_STUDIO_V60I",
                    "authority": "READ_ONLY_PROJECTION",
                    "available": True,
                    "summary": {
                        "work_items": 1,
                        "active": 1,
                        "complete": 0,
                        "stopped_or_blocked": 0,
                        "draft_prs": 0,
                        "evidence_records": 2,
                    },
                    "work_items": [{"work_item_id": "wrk_api"}],
                    "source_of_truth": "DURABLE_BRAIN_AND_EVIDENCE_RECORDS",
                    "merge_authority": "NONE",
                    "release_authority": "NONE",
                },
            }
        ),
        encoding="utf-8",
    )

    payload = load_snapshot(source, now=NOW)

    assert payload["snapshot_status"] == "CURRENT"
    assert payload["available"] is True
    assert payload["summary"]["projects"] == 1
    assert payload["summary"]["pass"] == 1
    assert payload["summary"]["certified_current"] == 1
    assert payload["summary"]["lanes"]["FULL_RUNTIME"] == 1
    assert payload["summary"]["shadow_false_negatives"] == 0
    assert payload["projects"][0]["repository"] == "owner/repo"
    assert payload["agent_operations"]["available"] is True
    assert payload["agent_operations"]["summary"]["work_items"] == 1
    assert payload["agent_operations"]["work_items"][0]["work_item_id"] == "wrk_api"


def test_control_center_missing_snapshot(tmp_path: Path) -> None:
    payload = load_snapshot(tmp_path / "missing.json")

    assert payload["snapshot_status"] == "MISSING"
    assert payload["available"] is False
    assert payload["projects"] == []
    assert payload["summary"]["projects"] == 0
    assert payload["agent_operations"]["available"] is False
    assert payload["agent_operations"]["work_items"] == []



def snapshot_at(when: datetime) -> dict:
    return {
        "schema_version": 1,
        "generated_at": when.isoformat(),
        "summary": {"pass": 1}, "projects": [{"result": "PASS"}], "recent": [],
    }


@pytest.mark.parametrize("record", [
    b"\xff", b"{", b'{"value":NaN}', b"null",
    b'{"schema_version":1,"generated_at":"2026-09-24T12:00:00Z","summary":{"other":1e309},"projects":[],"recent":[]}',
    {"schema_version": True}, {"schema_version": 2},
    {"generated_at": ""}, {"generated_at": "2026-09-24T12:00:00"},
    {"projects": [1]}, {"recent": {}}, {"summary": []},
    {"agent_operations": []}, {"summary": {"pass": "1"}},
    {"summary": {"pass": True}}, {"summary": {"fail": -1}},
])
def test_control_center_invalid_snapshot(tmp_path: Path, record: bytes | dict) -> None:
    source = tmp_path / "bad.json"
    if isinstance(record, bytes):
        source.write_bytes(record)
    else:
        source.write_text(json.dumps(snapshot_at(NOW) | record), encoding="utf-8")

    payload = load_snapshot(source, now=NOW)

    assert (payload["snapshot_status"], payload["available"]) == ("INVALID", False)
    assert payload["projects"] == [] and payload["summary"]["pass"] == 0


@pytest.mark.parametrize(("offset", "status"), [
    (-MAX_SNAPSHOT_AGE, "CURRENT"),
    (-MAX_SNAPSHOT_AGE - timedelta(seconds=1), "STALE"),
    (MAX_CLOCK_SKEW, "CURRENT"),
    (MAX_CLOCK_SKEW + timedelta(seconds=1), "INVALID"),
])
def test_control_center_snapshot_age(tmp_path: Path, offset: timedelta, status: str) -> None:
    source = tmp_path / "aged.json"
    source.write_text(json.dumps(snapshot_at(NOW + offset)), encoding="utf-8")
    payload = load_snapshot(source, now=NOW)

    assert payload["snapshot_status"] == status
    assert payload["available"] is (status == "CURRENT")
    if status == "STALE":
        assert payload["generated_at"] == (NOW + offset).isoformat()
        assert payload["projects"] == [] and payload["summary"]["pass"] == 0


def test_control_center_unreadable_snapshot_is_not_missing(tmp_path: Path) -> None:
    payload = load_snapshot(tmp_path, now=NOW)
    assert (payload["snapshot_status"], payload["available"]) == ("INVALID", False)


@pytest.mark.parametrize("summary, projects", [
    ({"projects": 0, "pass": 1, "fail": 0, "not_run": 0}, []),
    ({"projects": 2}, [{"result": "PASS"}]),
    ({"pass": 0}, [{"result": "PASS"}]),
    ({"fail": 1}, [{"result": "PASS"}]),
    ({"not_run": 0}, [{"result": "NOT_RUN"}]),
])
def test_control_center_inconsistent_aggregates(tmp_path: Path, summary: dict, projects: list) -> None:
    source = tmp_path / "inconsistent.json"
    source.write_text(json.dumps(snapshot_at(NOW) | {"summary": summary, "projects": projects}), encoding="utf-8")
    payload = load_snapshot(source, now=NOW)
    assert (payload["snapshot_status"], payload["available"]) == ("INVALID", False)
    assert payload["projects"] == [] and payload["summary"]["pass"] == 0


@pytest.mark.parametrize("projects, expected", [
    ([], {"projects": 0, "pass": 0, "fail": 0, "not_run": 0}),
    ([{"result": "PASS"}, {"result": "FAIL"}, {"result": "NOT_RUN"}, {}],
     {"projects": 4, "pass": 1, "fail": 1, "not_run": 2}),
    ([{"result": "PASS"}] * 100 + [{"result": "FAIL"}],
     {"projects": 101, "pass": 100, "fail": 1, "not_run": 0}),
])
def test_control_center_derives_full_aggregates(tmp_path: Path, projects: list, expected: dict) -> None:
    source = tmp_path / "valid.json"
    for summary in ({}, expected):
        source.write_text(json.dumps(snapshot_at(NOW) | {"summary": summary, "projects": projects}), encoding="utf-8")
        payload = load_snapshot(source, now=NOW)
        assert (payload["snapshot_status"], payload["available"]) == ("CURRENT", True)
        assert payload["summary"] == expected
        assert len(payload["projects"]) == min(100, len(projects))
