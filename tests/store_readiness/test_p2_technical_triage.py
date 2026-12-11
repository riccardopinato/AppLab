"""Technical P2 second-lot triage is never independent Store evidence."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import p2_technical_triage as triage


class TechnicalTriageTests(unittest.TestCase):
    def test_complete_portfolio_and_source_pins(self):
        data = triage.build(ROOT)
        self.assertEqual(data["authority"], "SOURCE_TRIAGE_ONLY")
        self.assertEqual(data["release_authority"], "NONE")
        self.assertEqual(data["counts"]["apps"], 24)
        self.assertEqual(data["counts"]["gates"], 336)
        self.assertEqual(data["counts"]["technical_check_slots"], 192)
        self.assertEqual(data["counts"]["privacy_ui_source_references"], 3)
        self.assertEqual(data["counts"]["source_listing_references"], 24)
        self.assertEqual(data["counts"]["technical_checks_closed"], 0)
        self.assertEqual(data["counts"]["store_certified"], 0)
        self.assertEqual(len(data["priority_work"]), 3)
        self.assertEqual(len(set(a["repository"] for a in data["apps"])), 24)
        self.assertTrue(all(len(a["source_sha"]) == 40
                            and len(a["manifest_git_blob_sha"]) == 40
                            and not a["store_ready"] for a in data["apps"]))

    def test_no_external_evidence_is_promoted(self):
        data = triage.build(ROOT)
        self.assertTrue(all(not c["closed"] for a in data["apps"]
                            for c in a["checks"]))
        self.assertTrue(all(not p["completed"] for p in data["priority_work"]))
        hold = [a for a in data["apps"] if a["release_hold"]]
        self.assertEqual([a["repository"] for a in hold], ["riccardopinato/World-Days"])
        self.assertTrue(all(c["status"] in
                            ("NOT_APPLICABLE_DECLARED_ONLY", "TECHNICAL_EVIDENCE_REQUIRED")
                            for a in data["apps"] for c in a["checks"]))

    def test_json_round_trip(self):
        data = triage.build(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "p2.json"
            target.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(json.loads(target.read_text())["counts"], data["counts"])


if __name__ == "__main__":
    unittest.main()
