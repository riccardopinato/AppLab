"""Regression tests for externally observed source HEADs (advisory; never release)."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import store_source_drift as drift


class SourceHeadDriftTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = json.loads(
            (ROOT / "integration/store-readiness/apps.json").read_text(encoding="utf-8"))
        self.observed = {
            "schema_version": 1,
            "authority": "GITHUB_HEAD_OBSERVATION_ONLY",
            "observed_at": "2026-12-10",
            "repositories": [
                {"repository": a["repository"], "head_sha": a["source_sha"]}
                for a in self.snapshot["apps"]
            ],
        }

    def test_synthetic_exact_head_preserves_nonrelease_authority(self):
        result = drift.compare(self.snapshot, self.observed)
        self.assertEqual(result["counts"]["app_snapshots"], 24)
        self.assertEqual(result["counts"]["UNCHANGED"], 24)
        self.assertEqual(result["independent_store_pass"], 0)
        self.assertEqual(result["release_authority"], "NONE")
        self.assertTrue(all(not a["release_authorized"] and not a["store_certified"]
                            for a in result["apps"]))
        self.assertTrue(next(a for a in result["apps"]
                             if a["repository"] == "riccardopinato/World-Days")["release_hold"])

    def test_drift_exits_nonzero_and_preserves_old_pin(self):
        self.observed["repositories"][0]["head_sha"] = "0" * 40
        result = drift.compare(self.snapshot, self.observed)
        self.assertEqual(result["counts"]["STALE_PIN"], 1)
        self.assertFalse(result["all_pins_current_in_supplied_observation"])
        self.assertEqual(result["independent_store_pass"], 0)
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "obs.json").write_text(json.dumps(self.observed), encoding="utf-8")
            (base / "apps.json").write_text(json.dumps(self.snapshot), encoding="utf-8")
            self.assertEqual(drift.main(["--snapshot", str(base / "apps.json"),
                                        "--observations", str(base / "obs.json"),
                                        "--out", str(base / "out.json")]), 2)
            self.assertEqual(json.loads((base / "out.json").read_text())["counts"]["STALE_PIN"], 1)

    def test_equal_manifest_blob_does_not_refresh_source_or_build_evidence(self):
        pin = self.snapshot["apps"][0]
        self.observed["repositories"][0].update(
            head_sha="0" * 40, manifest_blob_sha=pin["manifest_blob_sha"])
        result = drift.compare(self.snapshot, self.observed)
        row = next(a for a in result["apps"] if a["repository"] == pin["repository"])
        self.assertEqual(row["release_kit_manifest"]["state"], "SAME_BLOB")
        self.assertTrue(row["release_kit_manifest"]["bytes_reusable"])
        self.assertEqual(row["pinned_source_sha"], pin["source_sha"])
        self.assertEqual(row["exact_build_evidence_state"], "STALE_SOURCE")
        self.assertEqual(row["state"], "STALE_PIN")
        self.assertFalse(result["all_pins_current_in_supplied_observation"])
        self.assertFalse(row["release_authorized"] or row["store_certified"])
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "obs.json").write_text(json.dumps(self.observed), encoding="utf-8")
            self.assertEqual(drift.main(["--observations", str(base / "obs.json"),
                                         "--out", str(base / "out.json")]), 2)
            self.assertEqual(json.loads((base / "out.json").read_text())["counts"]["STALE_PIN"], 1)

    def test_changed_manifest_is_not_reusable(self):
        pin = self.snapshot["apps"][0]
        self.observed["repositories"][0].update(head_sha="0" * 40, manifest_blob_sha="1" * 40)
        row = next(a for a in drift.compare(self.snapshot, self.observed)["apps"]
                   if a["repository"] == pin["repository"])
        self.assertEqual(row["release_kit_manifest"]["state"], "CHANGED_BLOB")
        self.assertFalse(row["release_kit_manifest"]["bytes_reusable"])

    def test_old_head_only_inputs_do_not_imply_document_or_build_verification(self):
        rows = drift.compare(self.snapshot, self.observed)["apps"]
        self.assertTrue(all(a["release_kit_manifest"]["state"] == "NOT_COMPARED"
                            and not a["release_kit_manifest"]["bytes_reusable"]
                            and a["exact_build_evidence_state"] == "SOURCE_MATCH_ONLY" for a in rows))

    def test_invalid_blob_or_same_commit_conflict_fails_closed(self):
        self.observed["repositories"][0]["manifest_blob_sha"] = "short"
        with self.assertRaisesRegex(ValueError, "Invalid observed release-kit manifest blob"):
            drift.compare(self.snapshot, self.observed)
        self.observed["repositories"][0]["manifest_blob_sha"] = "1" * 40
        with self.assertRaisesRegex(ValueError, "Conflicting manifest blobs"):
            drift.compare(self.snapshot, self.observed)

    def test_absence_is_not_a_pass(self):
        self.observed["repositories"].pop()
        result = drift.compare(self.snapshot, self.observed)
        self.assertEqual(result["counts"]["NOT_OBSERVED"], 1)
        self.assertFalse(result["all_pins_current_in_supplied_observation"])

    def test_duplicate_or_invalid_observations_fail_closed(self):
        self.observed["repositories"].append(dict(self.observed["repositories"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            drift.compare(self.snapshot, self.observed)
        self.observed["repositories"].pop()
        self.observed["repositories"][0]["head_sha"] = "bad"
        with self.assertRaisesRegex(ValueError, "invalid"):
            drift.compare(self.snapshot, self.observed)

    def test_other_repository_observations_are_allowed(self):
        self.observed["repositories"].append({
            "repository": "riccardopinato/App-Factory-Core", "head_sha": "1" * 40})
        result = drift.compare(self.snapshot, self.observed)
        self.assertEqual(result["counts"]["UNCHANGED"], 24)
        self.assertTrue(result["all_pins_current_in_supplied_observation"])


if __name__ == "__main__":
    unittest.main()
