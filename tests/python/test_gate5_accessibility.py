"""CMP-1126-D4-02: WCAG-oriented release checks for charts and responsive UI."""

import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]


def test_streamlit_charts_have_exact_table_fallbacks_and_exclusion_copy():
    source = (ROOT / "app.py").read_text()
    assert "def accessible_chart_rows(chart)" in source
    assert "return chart.accessible_rows" in source
    assert source.count("st.dataframe(accessible_chart_rows(") >= 6
    assert ".accessible_label" in source
    assert "Exclusions:" in source


def test_responsive_shell_has_keyboard_touch_and_reduced_motion_guards():
    css = (ROOT / "docs" / "styles.css").read_text()
    assert re.search(r"button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible", css)
    assert "min-height: 44px" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "@media(max-width:600px)" in css
    assert ".table-scroll" in css
    assert "scroll-behavior: auto !important" in css


def test_documented_contrast_audit_covers_light_and_dark_wcag_aa_pairs():
    report = json.loads((ROOT / "docs" / "design-system-contrast.json").read_text())
    assert report["standard"] == "WCAG 2.2 AA"
    assert report["normalTextMinimum"] == 4.5
    for theme in ("light", "dark"):
        assert report["results"][theme]
        assert all(pair["ratio"] >= 4.5 for pair in report["results"][theme].values())
