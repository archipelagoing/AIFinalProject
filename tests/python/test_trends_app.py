# tests/python/test_trends_app.py
#
# Ticket CMP-1121-D2-02 (ticket 16, Gate 4): the trend charts in the running Streamlit app
# (AppTest). Acceptance: "Comparisons handle missing baseline."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_trends_app.py (NEW file)
#   Tests:     app.py -> show_trends (monthly trend chart, cumulative chart, sentences, tables)
#   Data:      fixtures/synthetic_oct.json + synthetic_sep.json, seeded via COMPASS_DB_PATH

import json
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
GUIDE_SENTENCES = [
    "Your spending fell by $48.50 a month (September to October).",
    "November only has data through Nov 4, so it's shown dashed and left out of the trend.",
    "No data for August.",
]


def _db(tmp_path, monkeypatch, with_september=True):
    path = tmp_path / "trends_app.db"
    con = connect(path)
    seed(con, load_fixture())
    if with_september:
        seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    con.close()
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))
    return path


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    return _db(tmp_path, monkeypatch)


@pytest.fixture
def oct_only_db(tmp_path, monkeypatch):
    return _db(tmp_path, monkeypatch, with_september=False)


def open_month(month) -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py"))
    app.session_state["no_animation"] = True
    app.run(timeout=60)
    assert not app.exception
    app.selectbox(key="overview_month").set_value(month).run(timeout=60)
    assert not app.exception
    return app


def markdown(app) -> list[str]:
    return [m.value for m in app.markdown]


def charts(app) -> list[dict]:
    return [json.loads(c.proto.spec) for c in app.get("vega_lite_chart")]


def test_trend_section_and_both_charts_render(seeded_db):
    app = open_month("2026-10")
    assert "Spending trends" in [s.value for s in app.subheader]
    specs = charts(app)
    assert len(specs) == 2
    assert specs[0]["title"] == "How did monthly spending change?"
    assert specs[1]["title"] == "When did October spending build up?"


def test_guide_sentences_under_the_trend_chart(seeded_db):
    app = open_month("2026-11")
    shown = markdown(app)
    for sentence in GUIDE_SENTENCES:
        assert sentence in shown


def test_every_chart_y_axis_starts_at_zero(seeded_db):
    app = open_month("2026-10")
    for spec in charts(app):
        for layer in spec.get("layer", [spec]):
            assert layer["encoding"]["y"]["scale"]["zero"] is True
            assert layer["encoding"]["y"]["scale"]["domain"][0] <= 0


def test_partial_month_is_dashed_in_the_app(seeded_db):
    app = open_month("2026-11")
    trend = charts(app)[0]
    assert any(layer["mark"].get("strokeDash") == [4, 4] for layer in trend["layer"])


def test_cumulative_caption_and_exclusions(seeded_db):
    app = open_month("2026-10")
    shown = markdown(app)
    assert "October spending came to $37.00." in shown
    assert "It dropped by $15.00 on Oct 20 because of refunds." in shown
    assert ("Not counted: T5 (transfer between your accounts), T6 (income, not spending)"
            in [c.value for c in app.caption])


def test_tables_are_offered_for_both_charts(seeded_db):
    app = open_month("2026-10")
    labels = [e.label for e in app.expander]
    assert labels.count("Show as table") >= 2


def test_october_only_says_not_enough_full_months(oct_only_db):
    app = open_month("2026-11")
    shown = markdown(app)
    assert "Not enough full months to show a trend yet." in shown
    assert not any("a month (" in s for s in shown)
    assert all("$0.00" not in s for s in shown if "trend" in s or "No data" in s)


def test_missing_month_is_null_in_the_app_chart_never_zero(seeded_db):
    app = open_month("2026-11")
    august = charts(app)[0]["layer"][0]["data"]["values"][0]
    assert august == {"month": "2026-08", "total_cents": None, "coverage": "missing",
                      "solid_cents": None, "total_text": "no data"}
