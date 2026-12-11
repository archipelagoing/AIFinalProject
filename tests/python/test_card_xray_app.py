# tests/python/test_card_xray_app.py
#
# Ticket CMP-1121-D2-01 (ticket 15, Gate 4): the X-Ray on every Wrapped card, in the running
# Streamlit app (AppTest). Acceptance: "Seven-card source inspection works."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_card_xray_app.py (NEW file)
#   Tests:     app.py -> show_wrapped_cards, render_card_xray, show_awards (now from saved
#              awards), the check lines under What If and Guess the Damage
#   Data:      fixtures/synthetic_oct.json + synthetic_sep.json, seeded via COMPASS_DB_PATH

import sqlite3
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
CARD_TITLES = ["Total spent", "Month-over-month change", "Top category", "Top merchant",
               "Biggest purchase", "Spending streak"]
HIDDEN = "These sources don't add up, so this card is hidden."


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    path = tmp_path / "card_xray_app.db"
    con = connect(path)
    seed(con, load_fixture())
    seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    con.close()
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))
    return path


def open_month(month="2026-10") -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py"))
    app.session_state["no_animation"] = True
    app.run(timeout=60)
    assert not app.exception
    app.selectbox(key="overview_month").set_value(month).run(timeout=60)
    assert not app.exception
    return app


def captions(app) -> list[str]:
    return [c.value for c in app.caption]


def markdown(app) -> list[str]:
    return [m.value for m in app.markdown]


def test_six_cards_and_awards_each_have_show_sources(seeded_db):
    app = open_month()
    assert "Wrapped cards" in [s.value for s in app.subheader]
    for title in CARD_TITLES:
        assert title in captions(app)
    labels = [e.label for e in app.expander]
    assert labels.count("Show sources") == 6               # cards 1-6
    assert "Show sources (2)" in labels and "Show sources (1)" in labels   # card 7: awards


def test_every_check_passes_on_the_fixture(seeded_db):
    app = open_month()
    text = captions(app)
    for check in ("Check: these rows add up to $37.00 OK",
                  "Check: ($37.00 - $85.50) / $85.50 = -56.7% OK",
                  "Check: $25.00 / $37.00 = 67.6% OK",
                  "Check: these rows add up to $25.00 OK",
                  "Check: 1 purchase of $40.00 OK",
                  "Check: 1 day in a row OK",
                  "Check: 2 visits OK"):
        assert check in text, check
    assert not [w for w in app.warning if w.value == HIDDEN]
    assert not [c for c in text if c.startswith("Check failed")]


def test_headlines_are_shown(seeded_db):
    app = open_month()
    shown = markdown(app)
    for headline in ("**$37.00**", "**-56.7%**", "**Shopping - 67.6% of your spending**",
                     "**Amazon - $25.00**", "**Amazon - $40.00**", "**1 day in a row**"):
        assert headline in shown, headline


def test_percentage_card_shows_both_row_sets_labelled(seeded_db):
    app = open_month()
    shown = markdown(app)
    assert "**September 2026** = $85.50" in shown and "**October 2026** = $37.00" in shown
    assert "**Shopping (part)** = $25.00" in shown and "**All spending** = $37.00" in shown


def test_exclusions_are_in_plain_words(seeded_db):
    app = open_month()
    left_out = [c for c in captions(app) if c.startswith("Left out: ")]
    assert any("transfer between your accounts" in c for c in left_out)
    assert any("income, not spending" in c for c in left_out)


def test_broken_evidence_hides_only_that_card(seeded_db):
    open_month()                                            # first view saves the cards
    con = sqlite3.connect(seeded_db)
    con.execute("DELETE FROM evidence WHERE transaction_id = 'T4' AND reason = 'numerator'")
    con.commit()
    con.close()
    app = open_month()
    assert [w.value for w in app.warning].count(HIDDEN) == 1
    assert "**Shopping - 67.6% of your spending**" not in markdown(app)
    assert "**$37.00**" in markdown(app)                    # the other cards still show
    assert app.button(key="wrapped_regenerate_2026-10") is not None


def test_regenerate_brings_a_hidden_card_back(seeded_db):
    open_month()
    con = sqlite3.connect(seeded_db)
    con.execute("DELETE FROM evidence WHERE transaction_id = 'T4' AND reason = 'numerator'")
    con.commit()
    con.close()
    app = open_month()
    app.button(key="wrapped_regenerate_2026-10").click().run(timeout=60)
    assert not app.exception
    assert HIDDEN not in [w.value for w in app.warning]
    assert "**Shopping - 67.6% of your spending**" in markdown(app)


def test_broken_award_evidence_hides_the_award(seeded_db):
    open_month()
    con = sqlite3.connect(seeded_db)
    award_id = con.execute("SELECT id FROM insights WHERE kind = 'award' AND payload_json LIKE '%Most Loyal%'"
                           ).fetchone()[0]
    con.execute("DELETE FROM evidence WHERE owner_id = ? AND transaction_id = 'T2'", (award_id,))
    con.commit()
    con.close()
    app = open_month()
    assert HIDDEN in [w.value for w in app.warning]
    assert "2 visits in October 2026" not in [m.value for m in app.markdown]
    assert app.button(key="awards_regenerate_2026-10") is not None


def test_september_explains_the_missing_mom_card(seeded_db):
    app = open_month("2026-09")
    assert ("Month-over-month change: not shown - the previous month isn't fully imported."
            in captions(app))
    assert [e.label for e in app.expander].count("Show sources") == 5


def test_partial_month_gets_no_wrapped_cards(seeded_db):
    app = open_month("2026-11")
    assert any("Wrapped cards wait for the full month" in i.value for i in app.info)


def test_what_if_shows_a_count_check_line(seeded_db):
    """What If (ticket 10) reuses the count rule; Guess the Damage's line appears after a reveal
    and is covered by test_card_xray.test_check_rows_for_what_if_and_guess."""
    app = open_month()
    checks = [c for c in captions(app) if c.startswith("Check: ")]
    assert any(c.endswith("purchases OK") or c.endswith("purchase OK") for c in checks)
