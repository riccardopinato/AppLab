"""Read-only authenticated HEAD observations must not invent fresh Store evidence."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import store_source_observer as observer


class HeadObserverTests(unittest.TestCase):
    def setUp(self):
        self.snap = {"schema_version": 1, "apps": [
            {"name": "W", "repository": "riccardopinato/World-Days",
             "source_sha": "1" * 40, "release_hold": True},
            {"name": "A", "repository": "riccardopinato/Agenda-per-Anna",
             "source_sha": "2" * 40, "release_hold": False},
        ]}
    def test_exact_main_observation_is_source_only(self):
        obs = observer.collect(self.snap, "token-for-test",
                               lambda repo, tok: "1" * 40 if repo.endswith("World-Days") else "2" * 40)
        self.assertTrue(obs["complete"])
        self.assertEqual(len(obs["repositories"]), 2)
        report = observer.compare(self.snap, obs)
        self.assertEqual(report["counts"]["UNCHANGED"], 2)
        self.assertEqual(report["independent_store_pass"], 0)
        self.assertEqual(report["release_authority"], "NONE")
        self.assertTrue(next(x for x in report["apps"] if x["repository"].endswith("World-Days"))["release_hold"])
    def test_stale_source_fails_comparator(self):
        obs = observer.collect(self.snap, "test",
                               lambda repo, tok: "a" * 40)
        self.assertEqual(observer.compare(self.snap, obs)["counts"]["STALE_PIN"], 2)
        self.assertFalse(observer.compare(self.snap, obs)["all_pins_current_in_supplied_observation"])
    def test_missing_permission_never_means_current(self):
        def fake(repo, token):
            if repo.endswith("World-Days"):
                raise PermissionError("private repo not accessible")
            return "2" * 40
        obs = observer.collect(self.snap, "test", fake)
        self.assertFalse(obs["complete"])
        self.assertEqual(obs["blockers"][0]["error_type"], "PermissionError")
        self.assertEqual(observer.compare(self.snap, obs)["counts"]["NOT_OBSERVED"], 1)
    def test_missing_token_prevents_network(self):
        with patch.object(observer, "fetch_main_sha", side_effect=AssertionError("network")):
            with self.assertRaisesRegex(ValueError, "SOURCE_READ_TOKEN_MISSING"):
                observer.collect(self.snap, "")
    def test_bad_repo_and_invalid_sha_are_fail_closed(self):
        self.snap["apps"][0]["repository"] = "other/repo"
        with self.assertRaisesRegex(ValueError, "Invalid"):
            observer.collect(self.snap, "test", lambda repo, tok: "a" * 40)
        self.snap["apps"][0]["repository"] = "riccardopinato/World-Days"
        obs = observer.collect(self.snap, "test", lambda repo, tok: "bad")
        self.assertFalse(obs["complete"])
        self.assertEqual(len(obs["blockers"]), 2)
    def test_live_cli_no_token_is_nonzero_and_never_uses_urlopen(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "snap.json").write_text(json.dumps(self.snap))
            with patch.dict("os.environ", {"APP_FACTORY_SOURCE_READ_TOKEN": ""}):
                with patch.object(observer, "urlopen", side_effect=AssertionError("network")):
                    rc = observer.main(["--snapshot", str(p / "snap.json"),
                                        "--out", str(p / "observation.json"),
                                        "--report", str(p / "report.json")])
            self.assertEqual(rc, 2)
            self.assertFalse((p / "report.json").exists())


if __name__ == "__main__":
    unittest.main()
