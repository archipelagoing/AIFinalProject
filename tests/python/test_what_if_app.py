# tests/python/test_what_if_app.py
#
# Ticket CMP-1119-D2-03 (Gate 3): the What If? widget in the running Streamlit app.
# Definition of success: changing k updates the metric at once; the average, count and
# disclaimer are always visible next to the result.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_what_if_app.py (NEW file)
#   Tests:     app.py -> show_what_if (called at the end of the overview card)
#   Data:      fixtures/synthetic_oct.json, seeded into a temp database via COMPASS_DB_PATH

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass.db import connect  # noqa: E402
from compass.scenarios import DISCLAIMER  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    path = tmp_path / "what_if_app.db"
    con = connect(path)
    seed(con, load_fixture())
    con.close()
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))
    return path


def october_starbucks() -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    assert not app.exception
    app.selectbox(key="overview_month").set_value("2026-10").run(timeout=30)
    app.selectbox(key="whatif_entity").set_value("Starbucks").run(timeout=30)
    assert not app.exception
    return app


def what_if_metric(app):
    labels = ("You'd save", "You'd spend extra")
    found = [m for m in app.metric if m.label in labels]
    assert len(found) == 1
    return found[0].label, found[0].value


def captions(app) -> list[str]:
    return [c.value for c in app.caption]


def assert_transparent(app, average="$6.00", count="2 purchases"):
    text = " ".join(captions(app))
    assert f"purchase of {average} across {count}." in text
    assert DISCLAIMER in captions(app)
    assert any("Refunds are not counted in the average" in m.value for m in app.markdown)


def test_default_shows_48_dollars_with_average_count_and_disclaimer(seeded_db):
    app = october_starbucks()
    assert app.number_input(key="whatif_k").value == 2
    assert app.number_input(key="whatif_weeks").value == 4
    assert what_if_metric(app) == ("You'd save", "$48.00")
    assert_transparent(app)
    assert any("Purchases used (2)" == e.label for e in app.expander)


def test_changing_k_updates_the_metric(seeded_db):
    app = october_starbucks()
    app.number_input(key="whatif_k").set_value(3).run(timeout=30)
    assert what_if_metric(app) == ("You'd save", "$72.00")
    assert_transparent(app)


def test_negative_k_means_extra_spending(seeded_db):
    app = october_starbucks()
    app.number_input(key="whatif_k").set_value(-1).run(timeout=30)
    app.number_input(key="whatif_weeks").set_value(2).run(timeout=30)
    assert what_if_metric(app) == ("You'd spend extra", "$12.00")
    assert_transparent(app)


def test_k_zero_saves_nothing(seeded_db):
    app = october_starbucks()
    app.number_input(key="whatif_k").set_value(0).run(timeout=30)
    assert what_if_metric(app) == ("You'd save", "$0.00")


def test_category_mode_and_refund_excluded(seeded_db):
    app = october_starbucks()
    app.radio(key="whatif_field").set_value("category").run(timeout=30)
    assert app.selectbox(key="whatif_entity").options == ["Coffee", "Shopping"]
    app.selectbox(key="whatif_entity").set_value("Shopping").run(timeout=30)
    assert what_if_metric(app) == ("You'd save", "$320.00")       # 2 x $40.00 x 4; the $15 refund is not averaged
    assert_transparent(app, average="$40.00", count="1 purchase")


def test_rent_what_if_still_renders_alongside(seeded_db):
    app = october_starbucks()
    assert not app.exception
    subheaders = [s.value for s in app.subheader]
    assert "What If? fewer purchases" in subheaders and "What If?" in subheaders
