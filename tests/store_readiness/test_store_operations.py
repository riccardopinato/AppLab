"""Fail-closed Store Operations handoff contract and regressions."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import store_operations as ops


class StoreOperationsTests(unittest.TestCase):
    def test_twenty_five_immutable_source_bound_app_handoffs(self):
        data = ops.build(ROOT)
        self.assertEqual(len(data["apps"]), 25)
        self.assertEqual(data["authority"], "PREPARATION_ONLY")
        self.assertEqual(data["release_authority"], "NONE")
        self.assertTrue(all(not a["store_certified"] and not a["release_authorized"]
                            and a["source_type"] == ops.SOURCE for a in data["apps"]))
        by_repo = {a["repository"]: a for a in data["apps"]}
        self.assertEqual(len(by_repo), 25)
        self.assertTrue(by_repo["riccardopinato/World-Days"]["release_hold"])
        self.assertEqual(by_repo["riccardopinato/World-Days"]["status"], "OWNER_HOLD")
        self.assertFalse(by_repo["riccardopinato/Send-to-pc"]["release_hold"])
        self.assertGreater(len(by_repo["riccardopinato/Send-to-pc"]["tasks"]["device"]), 2)
        self.assertTrue(any("app-ads.txt" in item for item in
                            by_repo["riccardopinato/Send-to-pc"]["tasks"]["owner"]))
        self.assertTrue(any("eliminazione" in item for item in
                            by_repo["riccardopinato/Agenda-per-Anna"]["tasks"]["engineering"]))
        self.assertFalse(any("app-ads.txt" in item for item in
                             by_repo["riccardopinato/ArtDrift-Infinite-Art-Gallery"]["tasks"]["owner"]))
        md = ops.markdown(data)
        self.assertIn("riccardopinato/Wonderlog", by_repo)
        self.assertEqual(by_repo["riccardopinato/Wonderlog"]["status"], "NOT_STORE_READY")
        self.assertTrue(all(row["status"] in {"NOT_STORE_READY", "OWNER_HOLD"} for row in data["apps"]))
        self.assertIn("## Send to PC", md)
        self.assertIn("## World Days", md)
        self.assertNotIn("- [x]", md)

    def test_tampered_snapshot_is_rejected(self):
        source = ROOT / "integration/store-readiness/snapshots/Send_to_PC_manifest.json"
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp)
            dirs = [
                "integration/store-readiness/snapshots",
                "frontend/public/store-readiness",
            ]
            for name in dirs:
                (fake / name).mkdir(parents=True, exist_ok=True)
            for path in [
                "integration/store-readiness/apps.json",
                "frontend/public/store-readiness/reports.json",
                "integration/store-readiness/snapshots/Send_to_PC_manifest.json",
                "integration/store-readiness/catalog_snapshot.json",
            ]:
                (fake / path).write_bytes((ROOT / path).read_bytes())
            inv_file = fake / "integration/store-readiness/apps.json"
            inv = json.loads(inv_file.read_text())
            inv["apps"] = [next(x for x in inv["apps"] if x["repository"] == "riccardopinato/Send-to-pc")]
            inv_file.write_text(json.dumps(inv))
            report_file = fake / "frontend/public/store-readiness/reports.json"
            report = json.loads(report_file.read_text())
            report["apps"] = [next(x for x in report["apps"] if x["repository"] == "riccardopinato/Send-to-pc")]
            report_file.write_text(json.dumps(report))
            tampered = fake / "integration/store-readiness/snapshots/Send_to_PC_manifest.json"
            tampered.write_bytes(source.read_bytes() + b" ")
            with self.assertRaisesRegex(ops.HandoffError, "Snapshot integrity"):
                ops.build(fake)
            # Restoring the manifest must not let duplicated/invented control rows pass.
            tampered.write_bytes(source.read_bytes())
            altered_report = json.loads(report_file.read_text())
            controls = altered_report["apps"][0]["controls"]
            altered_report["apps"][0]["controls"] = [dict(controls[0]) for _ in range(100)]
            report_file.write_text(json.dumps(altered_report))
            with self.assertRaisesRegex(ops.HandoffError, "Control catalog mapping drift"):
                ops.build(fake)

    def test_missing_or_untrusted_report_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp)
            (fake / "integration/store-readiness").mkdir(parents=True)
            (fake / "frontend/public/store-readiness").mkdir(parents=True)
            (fake / "integration/store-readiness/apps.json").write_text(json.dumps({
                "schema_version": 1, "apps": [{"name": "Bad", "repository": "a/b"}]
            }))
            (fake / "frontend/public/store-readiness/reports.json").write_text(json.dumps({
                "authority": "ADVISORY_ONLY", "release_authority": "NONE",
                "apps": [{"repository": "a/b", "verdict": "STORE_READY"}]
            }))
            with self.assertRaises(ops.HandoffError):
                ops.build(fake)


if __name__ == "__main__":
    unittest.main()
