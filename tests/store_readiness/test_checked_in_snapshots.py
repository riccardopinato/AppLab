"""Static AppLab Store Readiness snapshot drift checks; no Play certification."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import store_readiness as sr


class CommittedReadinessSnapshotTests(unittest.TestCase):
    def test_inventory_and_report_match_exact_snapshot_blobs(self):
        base = ROOT / "integration" / "store-readiness"
        inventory = json.loads((base / "apps.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "frontend/public/store-readiness/reports.json").read_text(encoding="utf-8"))
        self.assertEqual(len(inventory["apps"]), 24)
        self.assertEqual(len(report["apps"]), 24)
        self.assertEqual(report["authority"], "ADVISORY_ONLY")
        self.assertEqual(report["release_authority"], "NONE")
        self.assertEqual(report["catalog_blob_sha"], inventory["catalog_blob_sha"])
        catalog_file = base / "catalog_snapshot.json"
        catalog_raw = catalog_file.read_bytes()
        self.assertEqual(sr.git_blob_sha(catalog_raw), inventory["catalog_blob_sha"])
        canonical = json.loads(catalog_raw)
        controls = sr.validate_catalog(canonical)
        self.assertIn("P90", next(c for c in controls if c["id"] == "PER-03")["title"])
        self.assertIn("DEX", next(c for c in controls if c["id"] == "PER-08")["title"])
        self.assertEqual(inventory["catalog_candidate_sha"], "0e05783c15be1537b01661ffe9474075190777fc")
        self.assertEqual(inventory["catalog_blob_sha"], "706bef207787f46a7db1b2cc0d5768aad321744c")
        expected = [(c["id"], c["group"], c["title"], c.get("manifest_gate")) for c in controls]
        self.assertEqual(len(set(c[0] for c in expected)), 100)
        mapped_gates = {c[3] for c in expected if c[3]}
        self.assertEqual(len(mapped_gates), 14)
        self.assertEqual(len({r["repository"] for r in inventory["apps"]}), 24)
        hold = next(r for r in inventory["apps"] if r["repository"] == "riccardopinato/World-Days")
        self.assertTrue(hold["release_hold"])
        collisions = [r for r in report["apps"] if r.get("package_id") == "com.framelab.framelab"]
        self.assertEqual(len(collisions), 1)
        self.assertEqual(collisions[0]["repository"], "riccardopinato/FrameLab-Google-AI-Studio")
        self.assertFalse(any("IDENTITY_COLLISION" in b for b in collisions[0]["known_external_blockers"]))
        self.assertNotIn("riccardopinato/app-fotografia", {r["repository"] for r in inventory["apps"]})
        reports = {r["repository"]: r for r in report["apps"]}
        self.assertEqual(len(reports), 24)
        for app in inventory["apps"]:
            with self.subTest(repository=app["repository"]):
                self.assertIn(app["repository"], reports)
                r = reports[app["repository"]]
                self.assertEqual(r["source_sha"], app["source_sha"])
                self.assertEqual(r["manifest_git_blob_sha"], app["manifest_blob_sha"])
                self.assertTrue(app["manifest"])
                self.assertEqual(len(app["source_sha"]), 40)
                p = (base / app["manifest"]).resolve()
                self.assertTrue(p.is_relative_to(base.resolve()))
                raw = p.read_bytes()
                self.assertEqual(sr.git_blob_sha(raw), app["manifest_blob_sha"])
                doc = json.loads(raw)
                self.assertEqual(doc["app"]["repository"], app["repository"])
                self.assertEqual(doc["release_kit_version"], 1)
                self.assertEqual(r["manifest_integrity"], "EXACT_BLOB_MATCH")
                self.assertEqual(r["verdict"], "NOT_STORE_READY")
                self.assertFalse(r["store_certified"])
                self.assertEqual(len(r["controls"]), 100)
                self.assertEqual(sum(r["counts"].values()), 100)
                self.assertEqual(r["known_external_blockers"], app["known_external_blockers"])
                self.assertEqual(r["gates"], {k: v["status"] for k, v in doc["gates"].items()})
                self.assertEqual(len(r["gates"]), 14)
                self.assertEqual(set(r["gates"]), mapped_gates)
                report_controls = [(c["id"], c["group"], c["title"], c["manifest_gate"]) for c in r["controls"]]
                # This must fail even when a duplicated/omitted ID keeps the total at 100.
                self.assertEqual(report_controls, expected)
                self.assertEqual(len({c[0] for c in report_controls}), 100)
                self.assertEqual(r["counts"], {
                    state: sum(c["status"] == state for c in r["controls"])
                    for state in sr.VALID
                })
                self.assertEqual(r["counts"]["PASS"], 0)
                self.assertTrue(all(not c["independently_verified"] and c["status"] != "PASS" for c in r["controls"]))
                for control in r["controls"]:
                    gate = control["manifest_gate"]
                    if gate:
                        claimed = doc["gates"][gate]["status"]
                        self.assertEqual(control["declared_status"], claimed)
                        self.assertEqual(control["status"], claimed if claimed in {"FAIL", "BLOCKED", "NOT_APPLICABLE"} else "NOT_VERIFIED")
                    else:
                        self.assertEqual(control["status"], "NOT_VERIFIED")


if __name__ == "__main__":
    unittest.main()
