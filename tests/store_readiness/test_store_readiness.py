"""Fail-closed Store Readiness projection tests."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import store_readiness as sr

class ReadinessProjectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        gate_names = ["privacy_public", *sorted(sr.EXPECTED_GATES - {"privacy_public"})]
        self.catalog = {"schema_version": 1, "authority": "ADVISORY_CHECKLIST_ONLY",
                        "controls": [{"id": f"TST-{i:02}", "group": "TEST",
                                      "title": f"Control {i}",
                                      **({"manifest_gate": gate_names[i - 1]} if i <= len(gate_names) else {})}
                                     for i in range(1, 101)]}
        self.manifest = {"release_kit_version": 1,
                         "app": {"repository": "test/Battery", "application_id": "test.battery"},
                         "capabilities": {"accounts": False, "ads": True, "in_app_purchases": True,
                                          "cloud_sync": False, "foreground_service": True, "sensitive_permissions": True},
                         "gates": {gate: {"status": "NOT_APPLICABLE" if gate == "account_deletion" else "NOT_VERIFIED",
                                          "evidence": []} for gate in gate_names}}
        self.manifest["gates"]["privacy_public"] = {"status": "PASS", "evidence": ["claimed"]}
        self.raw = json.dumps(self.manifest).encode()
        (self.root / "manifest.json").write_bytes(self.raw)
        self.record = {"name": "Battery", "repository": "test/Battery",
                       "source_sha": "a" * 40, "manifest_blob_sha": sr.git_blob_sha(self.raw),
                       "manifest": "manifest.json"}

    def tearDown(self):
        self.temp.cleanup()

    def test_self_declared_pass_is_not_certification(self):
        row = sr.project(self.record, self.root, sr.validate_catalog(self.catalog))
        self.assertEqual(row["manifest_integrity"], "EXACT_BLOB_MATCH")
        self.assertEqual(row["verdict"], "NOT_STORE_READY")
        self.assertEqual(row["controls"][0]["declared_status"], "PASS")
        self.assertEqual(row["controls"][0]["status"], "NOT_VERIFIED")
        self.assertEqual(row["counts"]["PASS"], 0)
        self.assertFalse(row["store_certified"])

    def test_tampered_snapshot_is_rejected(self):
        (self.root / "manifest.json").write_bytes(self.raw + b" ")
        row = sr.project(self.record, self.root, sr.validate_catalog(self.catalog))
        self.assertEqual(row["verdict"], "INVALID_SOURCE")
        self.assertEqual(row["manifest_integrity"], "FAIL")

    def test_missing_manifest_is_pending_not_pass(self):
        row = sr.project({"name": "Other", "repository": "test/Other", "manifest": None},
                         self.root, sr.validate_catalog(self.catalog))
        self.assertEqual(row["verdict"], "ONBOARDING_PENDING")
        self.assertFalse(row["store_certified"])

    def test_catalog_binding_rejects_stale_bytes(self):
        catalog_file = self.root / "controls.json"
        inventory_file = self.root / "apps.json"
        catalog_file.write_text(json.dumps(self.catalog))
        inventory_file.write_text(json.dumps({
            "schema_version": 1, "catalog_blob_sha": "0" * 40, "apps": [self.record]}))
        with self.assertRaisesRegex(ValueError, "Catalog bytes"):
            sr.generate(catalog_file, inventory_file)

    def test_malformed_gate_is_invalid_source_not_exception(self):
        for malformed in (None, [], {"status": ["PASS"]},
                          {"status": None}, {"status": "UNEXPECTED"}):
            with self.subTest(malformed=malformed):
                updated = json.loads(json.dumps(self.manifest))
                updated["gates"]["privacy_public"] = malformed
                blob = json.dumps(updated).encode()
                (self.root / "manifest.json").write_bytes(blob)
                record = {**self.record, "manifest_blob_sha": sr.git_blob_sha(blob)}
                result = sr.project(record, self.root, sr.validate_catalog(self.catalog))
                self.assertEqual(result["verdict"], "INVALID_SOURCE")
                self.assertEqual(result["counts"]["PASS"], 0)

    def test_bad_manifest_does_not_abort_other_apps(self):
        good_path = self.root / "good.json"
        good_path.write_bytes(self.raw)
        bad = json.loads(json.dumps(self.manifest))
        bad["gates"]["privacy_public"] = None
        bad_blob = json.dumps(bad).encode()
        (self.root / "manifest.json").write_bytes(bad_blob)
        catalog_path = self.root / "catalog.json"
        catalog_bytes = json.dumps(self.catalog).encode()
        catalog_path.write_bytes(catalog_bytes)
        inventory_path = self.root / "apps.json"
        inventory_path.write_text(json.dumps({
            "schema_version": 1,
            "catalog_blob_sha": sr.git_blob_sha(catalog_bytes),
            "apps": [
                {**self.record, "manifest_blob_sha": sr.git_blob_sha(bad_blob)},
                {**self.record, "name": "Good", "manifest": "good.json",
                 "manifest_blob_sha": sr.git_blob_sha(self.raw)}
            ]
        }))
        result = sr.generate(catalog_path, inventory_path)
        self.assertEqual([x["verdict"] for x in result["apps"]],
                         ["INVALID_SOURCE", "NOT_STORE_READY"])

    def test_bad_catalog_fails(self):
        with self.assertRaises(ValueError):
            sr.validate_catalog({"schema_version": 1, "authority": "ADVISORY_CHECKLIST_ONLY", "controls": []})

if __name__ == "__main__":
    unittest.main()
