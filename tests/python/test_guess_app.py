# tests/python/test_guess_app.py
#
# Ticket CMP-1119-D2-02 (Gate 3): the Guess the Damage card in the running Streamlit app.
# Definition of success: AppTest submits a guess and finds the verdict text; invalid guesses
# never crash the page; the final displayed amount equals the X-Ray total for that month.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_guess_app.py (NEW file)
#   Tests:     app.py -> show_guess (called at the end of the overview card, after What If)
#   Data:      fixtures/synthetic_oct.json, seeded into a temp database via COMPASS_DB_PATH
#   The count-up animation is skipped with session_state["no_animation"] = True.

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass.db import connect  # noqa: E402
from compass.scenarios import GUESS_HELP, GUESS_NEGATIVE  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    path = tmp_path / "guess_app.db"
    con = connect(path)
    seed(con, load_fixture())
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


def guess(app: AppTest, text: str) -> AppTest:
    app.text_input(key="guess_text").input(text)
    reveal = [b for b in app.button if b.label == "Reveal"]
    assert len(reveal) == 1
    reveal[0].click().run(timeout=30)
    assert not app.exception
    return app


def you_spent(app):
    return [m.value for m in app.metric if m.label == "You spent"]


def markdown_text(app) -> str:
    return " ".join(m.value for m in app.markdown)


def test_amount_hidden_until_reveal(seeded_db):
    app = open_month()
    assert "Guess the Damage" in [s.value for s in app.subheader]
    assert app.text_input(key="guess_text").label == "How much did October 2026 cost you?"
    assert you_spent(app) == []
    assert any("stays hidden until you reveal" in c.value for c in app.caption)


def test_submit_guess_shows_exact_reveal_and_verdict(seeded_db):
    app = guess(open_month(), "$30")
    assert you_spent(app) == ["$37.00"]
    assert "Close: you were off by $7.00 (18.9%)." in markdown_text(app)
    assert any("Based on 3 purchases and 1 refund in October 2026" in c.value for c in app.caption)
    assert any(e.label == "See the receipts (4)" for e in app.expander)


def test_exact_guess_is_spot_on(seeded_db):
    app = guess(open_month(), "37")
    assert you_spent(app) == ["$37.00"]
    assert "Spot on: you were off by $0.00 (0.0%)." in markdown_text(app)


@pytest.mark.parametrize("text,message", [("abc", GUESS_HELP), ("5.755", GUESS_HELP), ("-5", GUESS_NEGATIVE)])
def test_invalid_guess_warns_and_never_crashes(seeded_db, text, message):
    app = guess(open_month(), text)
    warnings = [w.value for w in app.warning]
    assert warnings.count(message) == 1                   # the page has other, unrelated warnings
    assert not any(w.startswith(("Type an amount", "A guess", "Type a guess")) and w != message for w in warnings)
    assert you_spent(app) == []


def test_reveal_survives_a_rerun_and_play_again_clears_it(seeded_db):
    app = guess(open_month(), "$30")
    app.run(timeout=30)                                   # e.g. any other widget changed
    assert you_spent(app) == ["$37.00"]
    app.button(key="guess_reset").click().run(timeout=30)
    assert you_spent(app) == []
    assert app.text_input(key="guess_text").value == ""


def test_category_game(seeded_db):
    app = open_month()
    app.radio(key="guess_scope").set_value("category").run(timeout=30)
    assert app.selectbox(key="guess_category").options == ["Coffee", "Shopping"]
    app.selectbox(key="guess_category").set_value("Shopping").run(timeout=30)
    app = guess(app, "$40")
    assert you_spent(app) == ["$25.00"]                   # $40.00 purchase minus the $15.00 refund
    assert "Way off: you were off by $15.00 (60.0%)." in markdown_text(app)


def test_partial_month_not_offered(seeded_db):
    app = open_month("2026-11")
    assert any("November 2026 isn't complete" in i.value for i in app.info)
    assert [t for t in app.text_input if t.key == "guess_text"] == []


def test_what_if_and_rent_sections_still_render(seeded_db):
    app = open_month()
    subheaders = [s.value for s in app.subheader]
    assert {"Guess the Damage", "What If? fewer purchases", "What If?"} <= set(subheaders)
