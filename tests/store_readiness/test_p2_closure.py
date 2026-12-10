"""P2 source-only closure worklist: no accidental Store authority."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import p2_closure as p2


class P2ClosureTests(unittest.TestCase):
    def test_exact_pins_per_app_and_no_certification(self):
        data = p2.generate(ROOT)
        self.assertEqual(data["authority"], "PREPARATION_ONLY")
        self.assertEqual(data["release_authority"], "NONE")
        self.assertEqual(data["counts"], {
            "apps": 24, "gates": 336,
            "gates_open_for_evidence": sum(
                gate["p2_status"] == "OPEN_REQUIRES_INDEPENDENT_EVIDENCE"
                for row in data["apps"] for gate in row["gate_actions"]),
            "source_file_presence_proofs": 74, "distinct_source_files": 71,
            "store_certified": 0, "independent_pass": 0,
        })
        self.assertEqual(len({a["repository"] for a in data["apps"]}), 24)
        self.assertEqual(sum(a["release_hold"] for a in data["apps"]), 1)
        self.assertTrue(next(a for a in data["apps"]
                             if a["repository"] == "riccardopinato/World-Days")["release_hold"])
        self.assertTrue(all(not a["release_authorized"] and not a["store_certified"]
                            and len(a["gate_actions"]) == 14 for a in data["apps"]))
        self.assertTrue(all(not g["independently_certified"]
                            and g["p2_status"] in {
                                "OPEN_REQUIRES_INDEPENDENT_EVIDENCE",
                                "DECLARED_NA_NOT_EXTERNALLY_VERIFIED"}
                            for a in data["apps"] for g in a["gate_actions"]))

    def test_document_proof_only_and_capability_specific_gates(self):
        data = p2.generate(ROOT)
        rows = data["apps"]
        self.assertEqual(sum(a["source_documents"]["data_inventory"]["state"] ==
                             "FILE_PRESENT_AT_SOURCE_SHA_ONLY" for a in rows), 24)
        self.assertEqual(sum(a["source_documents"]["release_checklist"]["state"] ==
                             "FILE_PRESENT_AT_SOURCE_SHA_ONLY" for a in rows), 24)
        self.assertEqual(sum(a["source_documents"]["store_listing"]["state"] ==
                             "FILE_PRESENT_AT_SOURCE_SHA_ONLY" for a in rows), 23)
        self.assertEqual(sum(a["source_documents"]["privacy_in_app"]["state"] ==
                             "FILE_PRESENT_AT_SOURCE_SHA_ONLY" for a in rows), 3)
        by_repo = {a["repository"]: a for a in rows}
        self.assertEqual(by_repo["riccardopinato/World-Days"]["status"], "OWNER_HOLD")
        framelabs = [a for a in rows if a["package_id"] == "com.framelab.framelab"]
        self.assertEqual(len(framelabs), 1)
        self.assertEqual(framelabs[0]["repository"], "riccardopinato/FrameLab-Google-AI-Studio")
        self.assertNotIn("IDENTITY_COLLISION", repr(framelabs[0]["known_external_blockers"]))
        self.assertNotIn("riccardopinato/app-fotografia", by_repo)
        ads = {g["gate"]: g for g in by_repo["riccardopinato/Battery_Guard"]["gate_actions"]}
        self.assertIn("DEVICE", ads["ads_consent"]["responsible_lanes"])
        no_ads = {g["gate"]: g for g in by_repo["riccardopinato/ArtDrift-Infinite-Art-Gallery"]["gate_actions"]}
        self.assertEqual(no_ads["ads_consent"]["p2_status"], "DECLARED_NA_NOT_EXTERNALLY_VERIFIED")
        self.assertEqual(no_ads["ads_consent"]["responsible_lanes"], [])
        self.assertIn("in_app_purchases",
                      by_repo["riccardopinato/Battery_Guard"]["declared_capability_flags_requiring_review"])

    def test_tampered_proof_sha_is_rejected(self):
        old = p2._read
        def tampered(path):
            result = old(path)
            if path.name == "source_document_probes.json":
                result["apps"][0]["source_sha"] = "0" * 40
            return result
        with patch.object(p2, "_read", side_effect=tampered):
            with self.assertRaisesRegex(ValueError, "not source-pinned"):
                p2.generate(ROOT)

    def test_forged_document_blob_is_rejected(self):
        old = p2._read
        def tampered(path):
            result = old(path)
            if path.name == "source_document_probes.json":
                result["apps"][0]["verified_file_blobs"]["privacy_in_app"] = "a" * 40
            return result
        with patch.object(p2, "_read", side_effect=tampered):
            with self.assertRaisesRegex(ValueError, "blob asserted for missing document"):
                p2.generate(ROOT)

    def test_false_conditional_na_is_rejected(self):
        old = p2._read
        def tampered(path):
            result = old(path)
            if path.name == "Battery_Guard_manifest.json":
                result["gates"]["ads_consent"]["status"] = "NOT_APPLICABLE"
            return result
        with patch.object(p2, "_read", side_effect=tampered):
            with self.assertRaisesRegex(ValueError, "conditional capability/gate mismatch"):
                p2.generate(ROOT)

    def test_24_separate_actionable_dossiers_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            args = ["p2_closure.py", "--root", str(ROOT),
                    "--json", str(d / "p2.json"), "--per-app-dir", str(d / "apps")]
            with patch.object(sys, "argv", args):
                self.assertEqual(p2.main(), 0)
            output = json.loads((d / "p2.json").read_text(encoding="utf-8"))
            self.assertEqual(len(output["apps"]), 24)
            docs = list((d / "apps").glob("*.md"))
            self.assertEqual(len(docs), 24)
            all_text = "\n".join(f.read_text(encoding="utf-8") for f in docs)
            self.assertIn("SOLO PREPARAZIONE", all_text)
            self.assertIn("OWNER_HOLD", all_text)
            self.assertIn("FILE_PRESENT_AT_SOURCE_SHA_ONLY", all_text)
            self.assertIn("**Prova per chiusura:**", all_text)
            self.assertIn("upload certificate and package continuity", all_text)
            self.assertIn("licensed icon/graphics and owner approval", all_text)
            self.assertNotIn("- [x]", all_text)


if __name__ == "__main__":
    unittest.main()
