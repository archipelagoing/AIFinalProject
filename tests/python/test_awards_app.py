# tests/python/test_awards_app.py
#
# Ticket CMP-1119-D2-04 (Gate 3): the Money Awards cards in the running Streamlit app.
# Definition of success: every awarded card has a named metric, a value and evidence rows that
# resolve; no award when the eligibility rule isn't met; the card never crashes the page.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_awards_app.py (NEW file)
#   Tests:     app.py -> show_awards (called at the end of the overview card, after Guess the Damage)
#   Data:      fixtures/synthetic_oct.json (+ synthetic_sep.json), seeded into a temp database
#              via COMPASS_DB_PATH

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    path = tmp_path / "awards_app.db"
    con = connect(path)
    seed(con, load_fixture())
    seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    con.close()
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))
    return path


def open_month(month="2026-10") -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py"))
    app.session_state["no_animation"] = True
    app.run(timeout=30)
    assert not app.exception
    app.selectbox(key="overview_month").set_value(month).run(timeout=30)
    assert not app.exception
    return app


def captions(app) -> list[str]:
    return [c.value for c in app.caption]


def page_text(app) -> str:
    return " ".join([m.value for m in app.markdown] + captions(app) + [i.value for i in app.info])


def test_october_shows_two_award_cards(seeded_db):
    app = open_month()
    assert "Money Awards" in [s.value for s in app.subheader]
    assert "Award: Most Loyal" in captions(app)
    assert "Award: Big Ticket" in captions(app)
    text = page_text(app)
    assert "**Starbucks**" in text and "2 visits in October 2026" in text
    assert "**Amazon**" in text and "$40.00 on Oct 15, 2026" in text


def test_october_skipped_awards_are_not_shown(seeded_db):
    app = open_month()
    assert "Award: Refund Hero" not in captions(app)
    assert "Award: Category King" not in captions(app)


def test_each_card_has_show_sources(seeded_db):
    app = open_month()
    labels = [e.label for e in app.expander]
    assert "Show sources (2)" in labels      # Most Loyal: T1, T2
    assert "Show sources (1)" in labels      # Big Ticket: T3
    assert "2 purchases at Starbucks in this month." in captions(app)
    assert "The single largest purchase this month: $40.00." in captions(app)


def test_september_shows_one_card(seeded_db):
    app = open_month("2026-09")
    award_captions = [c for c in captions(app) if c.startswith("Award: ")]
    assert award_captions == ["Award: Big Ticket"]
    assert "$60.00 on Sep 20, 2026" in page_text(app)


def test_partial_month_gets_no_awards(seeded_db):
    app = open_month("2026-11")
    assert not app.exception
    assert not [c for c in captions(app) if c.startswith("Award: ")]
    assert any("awards wait for the full month" in i.value for i in app.info)
