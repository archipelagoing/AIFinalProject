# tests/python/test_overview.py
#
# Ticket CMP-1112-D2-05 (Gate 1 exit): the overview card's DATA, without Streamlit.
# Acceptance covered here: "Displays totals and coverage, not mocked numbers."
#   - golden values come from the real tools on the seeded T1-T7 database (no mocks);
#   - coverage and exclusions are always part of the data;
#   - every amount carries a result_id that resolves through explain_total;
#   - a disagreement between tools becomes the error state, never a wrong number.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_overview.py (NEW file)
#   Tests:     compass/overview.py
#   Uses:      tests/python/fixtures/golden_overview.json (expected values, worked by hand)
#              compass/seed_synthetic.py + synthetic_oct.json (the T1-T7 database, ticket 2)
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_overview.py

import ast
import json
import re
from datetime import date
from pathlib import Path

import pytest

from compass import overview, tools
from compass.db import connect, correct_classification
from compass.seed_synthetic import load_fixture, seed
from compass.tool_contracts import ERROR_INVALID_ARGS, ToolError, error_envelope

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden_overview.json"
CASES = json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]


@pytest.fixture
def con(tmp_path):
    """A brand-new database seeded with T1-T7. Closed after the test."""
    c = connect(tmp_path / "overview_test.db")
    seed(c, load_fixture())
    yield c
    c.close()


# ---------------------------------------------------------------------------
# 1. Golden values (exact cents, from the real tools)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_overview_matches_golden(con, case):
    for fix in case["corrections"]:
        correct_classification(con, fix["transaction_id"], fix["type"], fix["category"])
    data = overview.build_overview(con, case["month"])
    exp = case["expected"]

    assert data["state"] == exp["state"]
    assert data["period"]["label"] == exp["period_label"]
    for field in ("spending_cents", "spending_label", "gross_expense_cents", "refunds_cents",
                  "expense_count", "refund_count", "average_expense_cents", "excluded",
                  "excluded_text"):
        assert data[field] == exp[field], field
    assert data["cash_flow"]["income_cents"] == exp["income_cents"]
    assert data["cash_flow"]["net_cents"] == exp["net_cents"]
    assert data["coverage"]["status"] == exp["coverage_status"]
    assert data["coverage"]["text"] == exp["coverage_text"]
    assert data["coverage"]["accounts"] == exp["accounts"]
    assert [{k: row[k] for k in m} for row, m in zip(data["merchants"], exp["merchants"])] == exp["merchants"]
    assert len(data["merchants"]) == len(exp["merchants"])
    assert [{"category": r["category"], "spending_cents": r["spending_cents"]}
            for r in data["categories"]] == exp["categories"]


def test_overview_is_json_ready_and_deterministic(con):
    """Same database -> byte-identical card data (result_ids included)."""
    first = json.dumps(overview.build_overview(con, "2026-10"), sort_keys=True)
    second = json.dumps(overview.build_overview(con, "2026-10"), sort_keys=True)
    assert first == second


def test_card_recomputes_after_a_correction(con):
    """Not a cached or mocked number: a user correction changes the card."""
    before = overview.build_overview(con, "2026-10")
    correct_classification(con, "T1", "transfer", "Transfer")
    after = overview.build_overview(con, "2026-10")
    assert (before["spending_cents"], after["spending_cents"]) == (3700, 3125)
    assert after["result_id"] != before["result_id"]


# ---------------------------------------------------------------------------
# 2. Every amount is traceable (ready for ticket 7's X-Ray)
# ---------------------------------------------------------------------------

def test_headline_result_id_resolves_to_the_total(con):
    data = overview.build_overview(con, "2026-10")
    explained = tools.explain_total(con, data["result_id"])
    assert explained.included_sum_cents == -data["spending_cents"]  # bank sign: money out < 0
    assert list(explained.evidence_ids) == data["evidence_ids"] == ["T1", "T2", "T3", "T4"]
    assert [e.transaction_id for e in explained.excluded] == ["T5", "T6"]


def test_cash_flow_result_id_resolves_to_net(con):
    data = overview.build_overview(con, "2026-10")
    explained = tools.explain_total(con, data["cash_flow"]["result_id"])
    assert explained.included_sum_cents == data["cash_flow"]["net_cents"] == 196300


@pytest.mark.parametrize("group", ["merchants", "categories"])
def test_every_row_has_its_own_resolvable_result_id(con, group):
    data = overview.build_overview(con, "2026-10")
    ids = [row["result_id"] for row in data[group]]
    assert len(set(ids)) == len(ids) and data["result_id"] not in ids
    for row in data[group]:
        explained = tools.explain_total(con, row["result_id"])
        assert explained.included_sum_cents == -row["spending_cents"]
        assert list(explained.evidence_ids) == row["evidence_ids"]


def test_rows_and_exclusions_reconcile_to_source_transactions(con):
    """Included + excluded ids are exactly the month's rows; rows add up to the total."""
    data = overview.build_overview(con, "2026-10")
    listed = tools.get_transactions(con, date(2026, 10, 1), date(2026, 11, 1))
    included = set(data["evidence_ids"])
    excluded = {e["transaction_id"] for e in data["excluded"]}
    assert included | excluded == set(listed.evidence_ids) and not included & excluded
    assert sum(r["spending_cents"] for r in data["merchants"]) == data["spending_cents"]
    assert sum(r["spending_cents"] for r in data["categories"]) == data["spending_cents"]


def test_long_names_get_no_drilldown_instead_of_an_error(con):
    assert overview._line_result_id(con, date(2026, 10, 1), date(2026, 11, 1),
                                    "merchant", "x" * 81, 0) is None


# ---------------------------------------------------------------------------
# 3. Truncation never shrinks the total
# ---------------------------------------------------------------------------

def test_top_n_cuts_rows_not_the_total(con):
    data = overview.build_overview(con, "2026-10", top_n=1)
    assert [r["merchant"] for r in data["merchants"]] == ["Amazon"]
    assert data["merchants_truncated"] is True
    assert data["spending_cents"] == 3700


# ---------------------------------------------------------------------------
# 4. Error state: tool errors and reconciliation failures
# ---------------------------------------------------------------------------

def test_tool_error_becomes_error_envelope(con, monkeypatch):
    def boom(*args, **kwargs):
        raise ToolError(error_envelope(ERROR_INVALID_ARGS, "merchant_summary", "bad call", []))
    monkeypatch.setattr(tools, "merchant_summary", boom)
    data, error = overview.safe_build_overview(con, "2026-10")
    assert data is None
    assert error == {"error": ERROR_INVALID_ARGS, "tool": "merchant_summary",
                     "message": "bad call", "details": []}


def test_tools_disagreeing_blocks_the_card(con, monkeypatch):
    real = tools.net_cash_flow

    def drifted(*args, **kwargs):
        result = real(*args, **kwargs)
        return result.model_copy(update={"spending_cents": result.spending_cents + 1})
    monkeypatch.setattr(tools, "net_cash_flow", drifted)
    data, error = overview.safe_build_overview(con, "2026-10")
    assert data is None
    assert error["error"] == overview.ERROR_RECONCILIATION
    assert error["details"][0]["input"] == {"merchant_summary": 3700, "category_totals": 3700,
                                            "net_cash_flow": 3701}


def test_row_drilldown_disagreeing_blocks_the_card(con, monkeypatch):
    real = tools.merchant_summary

    def drifted(con_, start, end, *, merchant=None, top_n=10):
        result = real(con_, start, end, merchant=merchant, top_n=top_n)
        if merchant == "Amazon":
            return result.model_copy(update={"total_spending_cents": 1})
        return result
    monkeypatch.setattr(tools, "merchant_summary", drifted)
    with pytest.raises(overview.OverviewError) as info:
        overview.build_overview(con, "2026-10")
    assert info.value.envelope["details"][0]["loc"] == ["merchant", "Amazon"]


def test_reconciliation_code_is_not_a_model_tool_error_code():
    """The card's code must not leak into the tool contract Dev 4 builds against."""
    from compass.tool_contracts import ERROR_CODES
    assert overview.ERROR_RECONCILIATION not in ERROR_CODES


# ---------------------------------------------------------------------------
# 5. Months, labels and formatting helpers
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("month, expected", [
    ("2026-10", (date(2026, 10, 1), date(2026, 11, 1))),
    ("2026-12", (date(2026, 12, 1), date(2027, 1, 1))),
    ("2024-02", (date(2024, 2, 1), date(2024, 3, 1))),
])
def test_month_period(month, expected):
    assert overview.month_period(month) == expected


@pytest.mark.parametrize("bad", ["2026-13", "2026-00", "2026/10", "202610", "26-10"])
def test_month_period_rejects_bad_text(bad):
    with pytest.raises(ValueError):
        overview.month_period(bad)


def test_available_months_includes_gaps_and_handles_empty(con, tmp_path):
    assert overview.available_months(con) == ["2026-10", "2026-11"]
    empty = connect(tmp_path / "empty.db")
    try:
        assert overview.available_months(empty) == []
    finally:
        empty.close()


def test_available_months_spans_year_end():
    """Source dates are immutable in the repo DB (trigger), so use a stub connection."""
    class StubCon:
        def execute(self, sql):
            class Cursor:
                def fetchone(self):
                    return ("2026-10-03", "2027-01-02")
            return Cursor()
    assert overview.available_months(StubCon()) == ["2026-10", "2026-11", "2026-12", "2027-01"]


@pytest.mark.parametrize("cents, text", [(3700, "$37.00 spent"), (0, "$0.00 spent"),
                                         (-1500, "Net refund $15.00"), (123456, "$1,234.56 spent")])
def test_headline_text(cents, text):
    assert overview.headline_text(cents) == text


def test_money_text_and_excluded_text():
    assert overview.money_text(None) == "n/a"
    assert overview.money_text(-20000) == "-$200.00"
    assert overview.excluded_text([{"reason": "unknown"}]) == "1 item excluded from spending (1 unknown)"


def test_date_range_text_end_is_inclusive_and_spans_years():
    assert overview.date_range_text(date(2026, 10, 1), date(2026, 10, 31)) == "Oct 1 - Oct 31, 2026"
    assert overview.date_range_text(date(2026, 12, 30), date(2027, 1, 2)) == "Dec 30, 2026 - Jan 2, 2027"


def test_unknown_coverage_shows_activity_dates_not_complete(con):
    """CSVs from the repo importer have no import_coverage row: never claim 'complete'."""
    con.execute("DELETE FROM import_coverage")
    data = overview.build_overview(con, "2026-10")
    assert data["coverage"]["status"] == "unknown"
    assert data["coverage"]["text"] == "Oct 3 - Oct 31, 2026 (activity dates; coverage unverified)"


def test_table_rows_are_formatted_text_from_the_data(con):
    data = overview.build_overview(con, "2026-10")
    rows = overview.overview_rows(data, "merchant")
    assert rows[0] == {"Merchant": "Amazon", "Spending": "$25.00", "Purchases": 1, "Refunds": 1,
                       "Average purchase": "$40.00", "Source ID": data["merchants"][0]["result_id"]}
    assert overview.excluded_rows(data) == [
        {"Transaction": "T5", "Reason": "transfer", "Amount": "-$200.00"},
        {"Transaction": "T6", "Reason": "income", "Amount": "$2,000.00"}]


# ---------------------------------------------------------------------------
# 6. No hardcoded money in the card's production code
# ---------------------------------------------------------------------------

DOLLAR = re.compile(r"\$\s?\d")


def _non_doc_strings(tree: ast.AST) -> list[str]:
    """Every string literal in the code except docstrings (examples in docs are fine)."""
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body \
                and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
            docs.add(id(node.body[0].value))
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def test_no_hardcoded_dollar_amounts_in_overview_module():
    tree = ast.parse((ROOT / "compass" / "overview.py").read_text(encoding="utf-8"))
    assert [s for s in _non_doc_strings(tree) if DOLLAR.search(s)] == []


def test_no_hardcoded_dollar_amounts_in_overview_ui():
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    card = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name.startswith("show_overview")]
    assert {f.name for f in card} == {"show_overview", "show_overview_coverage", "show_overview_error"}
    found = [s for f in card for s in _non_doc_strings(f) if DOLLAR.search(s)]
    assert found == []
