# tests/python/test_contracts_app.py
#
# Ticket CMP-1114-D2-03: the Streamlit UI renders the RECORDED contract fixtures.
# The overview builder and the X-Ray builder are replaced by the fixtures from
# tests/contracts/, so this proves app.py works against the contract itself - if a fixture
# shape changes, the card or panel breaks here, not in a demo.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_contracts_app.py (NEW file)
#   Tests:     app.py show_overview / show_xray / render_xray against tests/contracts/ui.*
#   Note:      needs streamlit + pandas (AppTest). Skipped if streamlit is not installed.
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_contracts_app.py

import json
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass import overview, xray  # noqa: E402
from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "contracts"


def load(rel: str) -> dict:
    return json.loads((FIXTURES / rel).read_text(encoding="utf-8"))


@pytest.fixture
def app_with_fixtures(tmp_path, monkeypatch):
    """app.py with a seeded DB (for the month list) but every card/panel number from fixtures."""
    path = tmp_path / "contracts_app.db"
    con = connect(path)
    seed(con, load_fixture())
    con.close()
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))

    by_month = {"2026-10": load("ui.overview/oct.json"), "2026-11": load("ui.overview/nov_partial.json")}
    monkeypatch.setattr(overview, "safe_build_overview", lambda _con, month: (by_month[month], None))
    xrays = {"spending": load("ui.xray/oct_spending.json"),
             "net_cash_flow": load("ui.xray/oct_net_cash_flow.json"),
             "merchant:Amazon": load("ui.xray/oct_merchant_amazon.json"),
             "category:Coffee": load("ui.xray/oct_category_coffee.json")}
    fallback = load("ui.xray/compare_missing_period.json")
    monkeypatch.setattr(xray, "build_xray", lambda _con, target, **_kw: xrays.get(target["key"], fallback))


def run() -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    assert not app.exception
    return app


def test_overview_card_renders_recorded_october(app_with_fixtures):
    app = run()
    app.selectbox(key="overview_month").set_value("2026-10").run(timeout=30)
    assert not app.exception and not app.error
    metrics = {m.label: m.value for m in app.metric}
    assert metrics["Spending"] == "$37.00 spent"
    assert metrics["Net recorded cash flow"] == "$1,963.00"


def test_partial_month_renders_from_fixture(app_with_fixtures):
    app = run()
    app.selectbox(key="overview_month").set_value("2026-11").run(timeout=30)
    assert not app.exception
    assert any("Nov 1 - Nov 4, 2026" in c.value for c in app.caption)


def markdown(app) -> list[str]:
    return [str(e.value) for e in app.markdown]


def test_xray_panel_renders_recorded_breakdown(app_with_fixtures):
    app = run()
    app.selectbox(key="overview_month").set_value("2026-10").run(timeout=30)
    assert not app.exception and not app.error
    md = markdown(app)
    assert "**Spending, October 2026 — $37.00**" in md      # default target = spending
    assert "Included (4)" in md and "Excluded (2)" in md
    app.selectbox(key="xray_target_2026-10").set_value("merchant:Amazon").run(timeout=30)
    assert not app.exception
    assert "Included (2)" in markdown(app)


@pytest.mark.parametrize("fixture, shown", [
    ("ui.xray/error_reconciliation.json", "error"),
    ("ui.xray/stale_after_correction.json", "warning"),
    ("ui.xray/compare_missing_period.json", "info"),
])
def test_xray_non_ready_states_show_no_rows(app_with_fixtures, monkeypatch, fixture, shown):
    data = load(fixture)
    monkeypatch.setattr(xray, "build_xray", lambda _con, _target, **_kw: data)
    app = run()
    app.selectbox(key="overview_month").set_value("2026-10").run(timeout=30)
    assert not app.exception
    assert len(getattr(app, shown)) >= 1
    assert not any(m.startswith("Included (") for m in markdown(app))
