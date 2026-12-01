# tests/python/test_xray_app.py
#
# Ticket CMP-1114-D2-02 (Gate 2): the Financial X-Ray panel inside the real app.py,
# driven with Streamlit's AppTest (no browser).
#   - every amount on the overview card can be picked and its panel reconciles;
#   - excluded rows (or "None") and coverage always appear;
#   - the panel follows the month selector.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_xray_app.py (NEW file)
#   Tests:     app.py show_xray() / render_xray()
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_xray_app.py

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    path = tmp_path / "xray_app.db"
    con = connect(path)
    seed(con, load_fixture())
    con.close()
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))
    return path


def october_app() -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    assert not app.exception
    app.selectbox(key="overview_month").set_value("2026-10").run(timeout=30)
    assert not app.exception
    return app


def texts(elements) -> list[str]:
    return [e.value for e in elements]


def test_default_panel_is_october_spending(seeded_db):
    app = october_app()
    picker = app.selectbox(key="xray_target_2026-10")
    assert picker.value == "spending"
    assert any("Spending, October 2026 — $37.00" in t for t in texts(app.markdown))
    assert "✓ Included rows add up to $37.00" in texts(app.success)
    assert "Included (4)" in texts(app.markdown)
    assert "Excluded (2)" in texts(app.markdown)
    assert any(t.startswith("Coverage: Oct 1 - Oct 31, 2026 · 1 account") for t in texts(app.caption))
    assert not app.error


@pytest.mark.parametrize("key,total", [
    ("net_cash_flow", "$1,963.00"),
    ("merchant:Amazon", "$25.00"),
    ("merchant:Starbucks", "$12.00"),
    ("category:Shopping", "$25.00"),
    ("category:Coffee", "$12.00"),
])
def test_every_card_amount_opens_and_reconciles(seeded_db, key, total):
    app = october_app()
    app.selectbox(key="xray_target_2026-10").set_value(key).run(timeout=30)
    assert not app.exception and not app.error
    assert f"✓ Included rows add up to {total}" in texts(app.success)


def test_no_exclusions_shows_none(seeded_db):
    app = october_app()
    app.selectbox(key="xray_target_2026-10").set_value("category:Coffee").run(timeout=30)
    assert "Excluded (0)" in texts(app.markdown)
    assert "None" in texts(app.caption)


def test_panel_follows_month(seeded_db):
    app = october_app()
    app.selectbox(key="overview_month").set_value("2026-11").run(timeout=30)
    assert not app.exception
    assert "✓ Included rows add up to $6.00" in texts(app.success)
    assert any("partial or unverified period" in t for t in texts(app.caption))
