"""Regression coverage for inert accessibility nodes in Android visual QA."""
from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from visual_qa import analyze_ui  # noqa: E402


def _hierarchy(tmp_path: Path, *, clickable: str, checkable: str, focusable: str) -> Path:
    xml = (
        '<hierarchy><node class="android.widget.CheckBox" '
        'package="com.example.app" text="" content-desc="" '
        f'clickable="{escape(clickable)}" checkable="{escape(checkable)}" '
        f'focusable="{escape(focusable)}" enabled="true" '
        'bounds="[0,0][0,0]" /></hierarchy>'
    )
    path = tmp_path / "window.xml"
    path.write_text(xml, encoding="utf-8")
    return path


def test_inert_zero_bounds_checkbox_is_not_an_interactive_target(tmp_path: Path) -> None:
    path = _hierarchy(tmp_path, clickable="false", checkable="false", focusable="false")
    stats, findings = analyze_ui(path, 1440, 3120, "com.example.app")
    assert stats["enabled_interactive_count"] == 0
    assert not any(x.code in {"invalid_interactive_bounds", "small_touch_targets"} for x in findings)


def test_clickable_zero_bounds_checkbox_is_still_a_visual_error(tmp_path: Path) -> None:
    path = _hierarchy(tmp_path, clickable="true", checkable="false", focusable="false")
    stats, findings = analyze_ui(path, 1440, 3120, "com.example.app")
    assert stats["enabled_interactive_count"] == 1
    assert any(x.code == "invalid_interactive_bounds" for x in findings)


def test_focusable_zero_bounds_checkbox_is_still_a_visual_error(tmp_path: Path) -> None:
    path = _hierarchy(tmp_path, clickable="false", checkable="false", focusable="true")
    stats, findings = analyze_ui(path, 1440, 3120, "com.example.app")
    assert stats["enabled_interactive_count"] == 1
    assert any(x.code == "invalid_interactive_bounds" for x in findings)
