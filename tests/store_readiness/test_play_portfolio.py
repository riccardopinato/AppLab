"""Portfolio census and no-false-authority regression tests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import check_play_portfolio as portfolio


class PortfolioCensusTests(unittest.TestCase):
    def test_complete_portfolio_source(self):
        apps, infra = portfolio.validate()
        self.assertEqual((apps, infra), (30, 14))

    def test_merged_and_staging_cohorts_are_distinct(self):
        rows = json.loads(portfolio.P.read_text(encoding="utf-8"))["app_records"]
        def count(state):
            return sum(r["release_kit"] == state for r in rows)
        self.assertEqual(count("ON_MAIN_DECLARATION"), 10)
        self.assertEqual(count("MAIN_MANIFEST_IN_APPLAB_SNAPSHOT"), 14)
        inventory = json.loads((ROOT / "integration/store-readiness/apps.json").read_text(encoding="utf-8"))
        self.assertEqual(len(inventory["apps"]), 24)
        by_repo = {r["repository"]: r for r in inventory["apps"]}
        for row in rows:
            if row["release_kit"] == "MAIN_MANIFEST_IN_APPLAB_SNAPSHOT":
                self.assertEqual(by_repo[row["repository"]]["source_sha"], row["source_main_sha"])
                self.assertEqual(by_repo[row["repository"]]["manifest_blob_sha"], row["manifest_blob_sha"])
        self.assertEqual(count("OPEN_PR_NOT_ON_MAIN"), 1)
        framelabs = [r for r in rows if r.get("application_id") == "com.framelab.framelab"]
        self.assertEqual(len(framelabs), 1)
        self.assertEqual(framelabs[0]["repository"], "riccardopinato/FrameLab-Google-AI-Studio")
        self.assertEqual(count("STAGING_ON_MAIN"), 5)
        self.assertEqual(count("STAGING_PR_NOT_ON_MAIN"), 0)
        stages = [r for r in rows if r["release_kit"] == "STAGING_ON_MAIN"]
        self.assertEqual(len(stages), 5)
        self.assertTrue(all(len(r["staging_blob_sha"]) == 40 and len(r["staging_source_sha"]) == 40 and r["application_id"] is None for r in stages))
        self.assertEqual(sum(r["release_authorized"] for r in rows), 0)
        self.assertEqual(sum(r["store_certified"] for r in rows), 0)

    def test_no_promoting_unmerged_or_staging_without_immutable_evidence(self):
        source = json.loads(portfolio.P.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "apps.json"
            with patch.object(portfolio, "P", path):
                for corrupted in ("unmerged_pass", "stage_package", "main_without_blob"):
                    data = json.loads(json.dumps(source))
                    rows = data["app_records"]
                    if corrupted == "unmerged_pass":
                        row = next(r for r in rows if r["release_kit"] == "OPEN_PR_NOT_ON_MAIN")
                        row["proposal_pr_state"] = "MERGED"
                    elif corrupted == "stage_package":
                        row = next(r for r in rows if r["release_kit"] == "STAGING_ON_MAIN")
                        row["application_id"] = "not.a.real.release"
                    else:
                        row = next(r for r in rows if r["release_kit"] == "MAIN_MANIFEST_IN_APPLAB_SNAPSHOT")
                        row.pop("manifest_blob_sha")
                    path.write_text(json.dumps(data), encoding="utf-8")
                    with self.subTest(corrupted=corrupted), self.assertRaises(ValueError):
                        portfolio.validate()


if __name__ == "__main__":
    unittest.main()
