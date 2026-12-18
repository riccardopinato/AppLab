"""Preserve bounds and touch target checks except for proven inert placeholders."""
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from visual_qa import analyze_ui  # noqa: E402


PACKAGE = "com.example.fixture"
FLAGS = (
    "clickable", "checkable", "focusable", "long-clickable", "scrollable",
    "focused", "checked", "selected", "password",
)
LABELS = ("text", "content-desc", "resource-id")
INERT_NODE = {
    "class": "android.widget.CheckBox", "package": PACKAGE, "enabled": "true",
    "index": "0", "bounds": "[0,0][0,0]",
    **dict.fromkeys(LABELS, ""), **dict.fromkeys(FLAGS, "false"),
}


class VisualQaInertCheckboxTests(unittest.TestCase):
    def analyze(self, *, child=None, raw_text=None, **overrides):
        attrs = INERT_NODE | overrides
        root = ET.Element("hierarchy")
        node = ET.SubElement(root, "node", {key: value for key, value in attrs.items() if value is not None})
        node.text = raw_text
        if child is not None:
            ET.SubElement(node, child)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "window.xml"
            ET.ElementTree(root).write(path, encoding="utf-8")
            stats, findings = analyze_ui(path, 1440, 3120, PACKAGE)
        return stats["enabled_interactive_count"], {finding.code for finding in findings}

    def assert_invalid_bounds(self, **changes):
        enabled, codes = self.analyze(**changes)
        self.assertEqual(enabled, 1)
        self.assertIn("invalid_interactive_bounds", codes)

    def test_exact_anonymous_placeholder(self):
        self.assertEqual(self.analyze(), (0, set()))

    def test_flags_true_unknown_or_missing_do_not_exempt(self):
        for key in FLAGS:
            for value in ("true", "unknown", None):
                with self.subTest(key=key, value=value):
                    self.assert_invalid_bounds(**{key: value})

    def test_label_description_id_and_missing_metadata_do_not_exempt(self):
        for key in LABELS:
            for value in ("Specified", None):
                with self.subTest(key=key, value=value):
                    self.assert_invalid_bounds(**{key: value})
        for key in ("actions", "accessibility-action"):
            with self.subTest(key=key):
                self.assert_invalid_bounds(**{key: "click"})

    def test_child_action_and_text_are_not_silently_discarded(self):
        self.assert_invalid_bounds(child="action")
        self.assert_invalid_bounds(raw_text="Action")

    def test_other_class_and_non_origin_bounds_do_not_exempt(self):
        self.assert_invalid_bounds(**{"class": "android.widget.Button"})
        self.assert_invalid_bounds(bounds="[50,50][50,50]")
        self.assert_invalid_bounds(bounds="[0,0][0,50]")
        self.assert_invalid_bounds(bounds="[0,0][50,0]")

    def test_positive_size_small_target_keeps_safety_net_unlike_broad_269(self):
        for cls in ("android.widget.CheckBox", "android.widget.Button"):
            with self.subTest(cls=cls):
                enabled, codes = self.analyze(
                    **{"class": cls, "bounds": "[20,20][32,32]", "text": "Action"}
                )
                self.assertEqual(enabled, 1)
                self.assertIn("small_touch_targets", codes)

    def test_disabled_nodes_stay_excluded(self):
        self.assertEqual(self.analyze(enabled="false", clickable="true"), (0, set()))
