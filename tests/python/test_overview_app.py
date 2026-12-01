# tests/python/test_overview_app.py
#
# Ticket CMP-1112-D2-05 (Gate 1 exit): the overview card in the REAL Streamlit app.
# Uses Streamlit's AppTest, the same way test_phase2.py / test_phase5.py already do.
#
# The four states from the Week 1 guide, mapped to Streamlit:
#   loading  -> st.spinner while compass.overview builds the data (AppTest runs to completion,
#               so this is checked by the code path, not a screenshot)
#   data     -> metrics + coverage + exclusions + merchant table   (seeded T1-T7)
#   empty    -> "No transactions in December 2026"                  (a gap month)
#   error    -> st.error with the envelope message, NO metrics      (tool error / drift)
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_overview_app.py (NEW file)
#   Tests:     app.py show_overview / show_overview_coverage / show_overview_error
#
# HOW TO RUN (needs streamlit: pip install -r requirements.txt)
#   python -m pytest -v tests/python/test_overview_app.py

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from compass.db import connect, correct_classification  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CARD_METRICS = {"Spending", "Purchases", "Refunds", "Net recorded cash flow"}


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    """A seeded T1-T7 database that app.py opens through COMPASS_DB_PATH."""
    path = tmp_path / "overview_app.db"
    con = connect(path)
    seed(con, load_fixture())
    con.close()
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))
    return path


def run_app() -> AppTest:
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    assert not app.exception
    return app


def metrics(app) -> dict:
    return {m.label: m.value for m in app.metric if m.label in CARD_METRICS}


def texts(elements) -> list[str]:
    return [e.value for e in elements]


# ---------------------------------------------------------------------------
# Data state
# ---------------------------------------------------------------------------

def test_card_shows_october_totals_coverage_and_exclusions(seeded_db):
    app = run_app()
    assert "Financial overview" in texts(app.subheader)
    app.selectbox(key="overview_month").set_value("2026-10").run(timeout=30)
    assert not app.exception and not app.error
    assert metrics(app) == {"Spending": "$37.00 spent", "Purchases": "3", "Refunds": "1",
                            "Net recorded cash flow": "$1,963.00"}
    captions = texts(app.caption)
    assert "October 2026 · Data: Oct 1 - Oct 31, 2026 · 1 account" in captions
    assert "2 items excluded from spending (1 income, 1 transfer)" in captions
    assert any(c.startswith("Average purchase: $17.33") for c in captions)
    merchants = next(d.value for d in app.dataframe if "Merchant" in d.value.columns)
    # The "Excluded from spending" table is drawn first, so find the table by its column.
    assert list(merchants["Merchant"]) == ["Amazon", "Starbucks"]
    assert list(merchants["Spending"]) == ["$25.00", "$12.00"]
    assert all(str(v).startswith("res_") for v in merchants["Source ID"])


def test_default_month_is_latest_and_partial_period_is_warned(seeded_db):
    app = run_app()
    assert app.selectbox(key="overview_month").value == "2026-11"
    assert metrics(app)["Spending"] == "$6.00 spent"
    assert any(w.startswith("Partial period: data covers only Nov 1 - Nov 4, 2026")
               for w in texts(app.warning))


def test_card_uses_real_data_not_mocks(seeded_db):
    """Change the database -> the card changes on the next run."""
    app = run_app()
    app.selectbox(key="overview_month").set_value("2026-10").run(timeout=30)
    assert metrics(app)["Spending"] == "$37.00 spent"
    con = connect(seeded_db)
    correct_classification(con, "T3", "transfer", "Transfer")
    con.close()
    app.run(timeout=30)
    assert metrics(app)["Spending"] == "Net refund $3.00"
    assert "3 items excluded from spending (1 income, 2 transfer)" in texts(app.caption)


def test_no_card_when_nothing_is_imported(tmp_path, monkeypatch):
    monkeypatch.setenv("COMPASS_DB_PATH", str(tmp_path / "empty.db"))
    app = run_app()
    assert "Financial overview" not in texts(app.subheader)
    assert not metrics(app)
    assert any("No transactions imported yet" in i for i in texts(app.info))


def test_card_works_on_the_bundled_demo_statement(tmp_path, monkeypatch):
    """Importer CSVs have no import_coverage rows: coverage shows as unverified, no error."""
    monkeypatch.setenv("COMPASS_DB_PATH", str(tmp_path / "demo.db"))
    app = run_app()
    app.button(key="load_checking").click().run(timeout=30)
    assert not app.exception and not app.error
    assert set(metrics(app)) == CARD_METRICS
    assert any("Statement coverage is not recorded" in w for w in texts(app.warning))


# ---------------------------------------------------------------------------
# Empty and error states (driven through the real show_overview with one patch each)
# ---------------------------------------------------------------------------

SCRIPT = '''
import os, sys
from contextlib import closing
sys.path.insert(0, {root!r})
import app
from compass import db, overview, tools
from compass.tool_contracts import ERROR_INVALID_ARGS, ToolError, error_envelope

saved = (overview.available_months, tools.merchant_summary, tools.net_cash_flow)
mode = {mode!r}
if mode == "empty":
    overview.available_months = lambda con: ["2026-10", "2026-12"]
elif mode == "tool_error":
    def boom(*a, **k):
        raise ToolError(error_envelope(ERROR_INVALID_ARGS, "merchant_summary",
                                       "Arguments for merchant_summary failed validation (1 problem).", []))
    tools.merchant_summary = boom
elif mode == "drift":
    real = tools.net_cash_flow
    tools.net_cash_flow = lambda *a, **k: real(*a, **k).model_copy(update={{"net_cents": 1}})
try:
    with closing(db.connect(os.environ["COMPASS_DB_PATH"])) as con:
        app.show_overview(con)
finally:
    overview.available_months, tools.merchant_summary, tools.net_cash_flow = saved
'''


def run_card(mode: str, month: str | None = None) -> AppTest:
    app = AppTest.from_string(SCRIPT.format(root=str(ROOT), mode=mode))
    if month:
        app.session_state["overview_month"] = month
    app.run(timeout=30)
    assert not app.exception
    return app


def test_empty_month_says_so_instead_of_zero(seeded_db):
    app = run_card("empty", month="2026-12")
    assert any(i.startswith("No transactions in December 2026") for i in texts(app.info))
    assert not metrics(app) and not app.dataframe


def test_tool_error_shows_message_and_no_numbers(seeded_db):
    app = run_card("tool_error")
    assert any("Couldn't load spending for November 2026" in e and "failed validation" in e
               for e in texts(app.error))
    assert "Error code: invalid_tool_arguments · tool: merchant_summary" in texts(app.caption)
    assert not metrics(app) and not app.dataframe


def test_reconciliation_failure_shows_error_and_no_numbers(seeded_db):
    app = run_card("drift")
    assert any("did not reconcile" in e for e in texts(app.error))
    assert "Error code: overview_reconciliation_failed · tool: overview" in texts(app.caption)
    assert not metrics(app) and not app.dataframe
