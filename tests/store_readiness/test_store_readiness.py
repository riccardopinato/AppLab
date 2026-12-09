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
        self.catalog = {"schema_version": 1, "authority": "ADVISORY_CHECKLIST_ONLY",
                        "controls": [{"id": f"TST-{i:02}", "group": "TEST",
                                      "title": f"Control {i}",
                                      **({"manifest_gate": "privacy_public"} if i == 1 else {})}
                                     for i in range(1, 101)]}
        self.manifest = {"release_kit_version": 1,
                         "app": {"repository": "test/Battery", "application_id": "test.battery"},
                         "capabilities": {"accounts": False},
                         "gates": {"privacy_public": {"status": "PASS", "evidence": ["claimed"]}}}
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

    def test_bad_catalog_fails(self):
        with self.assertRaises(ValueError):
            sr.validate_catalog({"schema_version": 1, "authority": "ADVISORY_CHECKLIST_ONLY", "controls": []})

if __name__ == "__main__":
    unittest.main()
