# tests/python/test_compare_periods.py
#
# Ticket CMP-1114-D2-01 (Gate 2): compare_periods and category_trend end-to-end on a real
# (temporary) SQLite database: model-style JSON -> validate -> coverage + ticket 4 summaries
# -> compass/periods.py rules -> result + evidence -> explain_total.
# Acceptance covered here: "Correct month delta and zero-denominator behavior."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_compare_periods.py (NEW file)
#   Tests:     compass/evidence.py (_period_value, _compare_periods, _category_trend)
#              compass/tools.py (compare_periods, category_trend, handle_tool_call)
#              compass/tool_contracts.py (ComparePeriodsArgs, CategoryTrendArgs, results)
#   Uses:      tests/python/fixtures/golden_compare.json   -> expected outputs (worked by hand)
#              tests/python/fixtures/synthetic_gym_nov.json -> T8 Gym, for the zero baseline
#              compass/seed_synthetic.py + synthetic_oct.json -> the T1-T7 database (ticket 2)
#   Same setup style as test_spending_tools.py (ticket 4): one fresh database per test.
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_compare_periods.py

import json
from datetime import date
from pathlib import Path

import pytest

from compass.db import connect, correct_classification
from compass.seed_synthetic import load_fixture, seed
from compass.tool_contracts import (
    ERROR_INVALID_ARGS,
    TOOLS,
    CompareResult,
    ToolError,
    TrendResult,
    tool_definitions,
)
from compass.tools import (
    category_summary,
    category_trend,
    compare_periods,
    explain_total,
    handle_tool_call,
    merchant_summary,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOLDEN = json.loads((FIXTURES / "golden_compare.json").read_text(encoding="utf-8"))
COMPARE_CASES = GOLDEN["compare_cases"]
TREND_CASES = GOLDEN["trend_cases"]
GYM_FIXTURE = FIXTURES / "synthetic_gym_nov.json"

SEP = {"start": "2026-09-01", "end": "2026-10-01"}
OCT = {"start": "2026-10-01", "end": "2026-11-01"}
NOV = {"start": "2026-11-01", "end": "2026-12-01"}


@pytest.fixture
def con(tmp_path):
    """A brand-new database in a temp folder, seeded with T1-T7. Closed after the test."""
    c = connect(tmp_path / "compass_test.db")
    seed(c, load_fixture())
    yield c
    c.close()


def add_gym(con):
    """Seed T8 (Gym -3000 on Nov 2) on top of T1-T7."""
    seed(con, load_fixture(GYM_FIXTURE), allow_other_data=True)


def call(con, tool, args):
    """Call a tool the way the model does (JSON text in, dict out); fail if it errored."""
    result = handle_tool_call(con, tool, json.dumps(args))
    assert "error" not in result, result
    return result


def error_of(con, tool, args):
    result = handle_tool_call(con, tool, json.dumps(args))
    assert "error" in result, result
    return result


# ---------------------------------------------------------------------------
# 1. Golden cases: exact cents, pct text, statuses, warnings, evidence
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", COMPARE_CASES, ids=[c["name"] for c in COMPARE_CASES])
def test_golden_compare(con, case):
    if case.get("extra_fixture") == "gym":
        add_gym(con)
    got = call(con, "compare_periods", case["args"])
    want = case["expected"]
    actual = {
        "a_total_cents": got["a"]["total_cents"], "b_total_cents": got["b"]["total_cents"],
        "a_status": got["a"]["status"], "b_status": got["b"]["status"],
        "delta_cents": got["delta_cents"], "pct_change": got["pct_change"],
        "warnings": got["warnings"],
        "a_evidence_ids": got["a"]["evidence_ids"], "b_evidence_ids": got["b"]["evidence_ids"],
    }
    assert actual == want, case["name"]


@pytest.mark.parametrize("case", TREND_CASES, ids=[c["name"] for c in TREND_CASES])
def test_golden_trend(con, case):
    got = call(con, "category_trend", case["args"])
    series = [{k: p[k] for k in ("month", "total_cents", "status", "evidence_ids")} for p in got["series"]]
    assert series == case["expected"]["series"], case["name"]
    assert got["warnings"] == case["expected"]["warnings"]


def test_golden_fixture_is_well_formed():
    names = [c["name"] for c in COMPARE_CASES + TREND_CASES]
    assert len(names) == len(set(names)) >= 13
    for c in COMPARE_CASES:
        e = c["expected"]
        # Hand-worked numbers are self-consistent: delta = b - a whenever both are known.
        if e["a_total_cents"] is not None and e["b_total_cents"] is not None:
            assert e["delta_cents"] == e["b_total_cents"] - e["a_total_cents"], c["name"]
        else:
            assert e["delta_cents"] is None and e["pct_change"] is None, c["name"]


# ---------------------------------------------------------------------------
# 2. Non-negotiables
# ---------------------------------------------------------------------------

def test_missing_period_is_null_never_zero(con):
    got = call(con, "compare_periods", {"a": SEP, "b": OCT})
    assert got["a"]["total_cents"] is None and got["a"]["source_result_id"] is None
    assert got["delta_cents"] is None and got["pct_change"] is None
    assert "missing_period" in got["warnings"]


def test_zero_baseline_returns_null_and_no_baseline(con):
    add_gym(con)
    got = call(con, "compare_periods", {"scope": "category", "name": "Gym", "a": OCT, "b": NOV})
    assert got["a"]["total_cents"] == 0 and got["delta_cents"] == 3000
    assert got["pct_change"] is None and "no_baseline" in got["warnings"]


def test_pct_change_is_text_and_no_floats_anywhere(con):
    got = call(con, "compare_periods", {"scope": "category", "name": "Coffee", "a": OCT, "b": NOV})
    assert got["pct_change"] == "-50.0"

    def floats(node):
        if isinstance(node, float):
            yield node
        elif isinstance(node, dict):
            for v in node.values():
                yield from floats(v)
        elif isinstance(node, list):
            for v in node:
                yield from floats(v)

    trend = call(con, "category_trend", {"category": "Coffee", "end_month": "2026-11-01", "months": 3})
    assert list(floats(got)) == [] and list(floats(trend)) == []


def test_partial_warning_travels_in_the_result_not_a_log(con):
    got = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01")
    assert isinstance(got, CompareResult)
    assert got.warnings == ("partial_period",)
    assert got.b.coverage.complete is False


def test_unknown_coverage_shows_recorded_totals_with_unverified_warning(con):
    # The repo's importer doesn't fill import_coverage yet. Rows with no coverage record are
    # real rows: their totals are shown, but the period is flagged, never called complete.
    with con:
        con.execute("DELETE FROM import_coverage")
    got = call(con, "compare_periods", {"scope": "category", "name": "Coffee", "a": OCT, "b": NOV})
    assert (got["a"]["status"], got["b"]["status"]) == ("unknown", "unknown")
    assert (got["a"]["total_cents"], got["b"]["total_cents"]) == (1200, 600)
    assert got["delta_cents"] == -600 and got["pct_change"] == "-50.0"
    assert got["warnings"] == ["unverified_period"]
    # September has neither rows nor coverage: still missing, not unknown.
    sep = call(con, "compare_periods", {"a": SEP, "b": OCT})
    assert sep["a"]["status"] == "missing" and sep["warnings"] == ["missing_period", "unverified_period"]


# ---------------------------------------------------------------------------
# 3. Reconciliation with ticket 4 and evidence (ticket 7 X-Ray readiness)
# ---------------------------------------------------------------------------

def test_compared_totals_equal_the_summary_tools(con):
    got = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01",
                          scope="category", name="Coffee")
    oct_summary = category_summary(con, "2026-10-01", "2026-11-01", category="Coffee")
    assert got.a.total_cents == oct_summary.total_spending_cents
    assert got.a.source_result_id == oct_summary.result_id
    m = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01",
                        scope="merchant", name="Amazon")
    assert m.a.source_result_id == merchant_summary(con, "2026-10-01", "2026-11-01",
                                                    merchant="Amazon").result_id


def test_every_period_source_id_resolves_and_reconciles(con):
    got = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01")
    for value in (got.a, got.b):
        x = explain_total(con, value.source_result_id)
        assert x.evidence_ids == value.evidence_ids
        assert -x.included_sum_cents == value.total_cents
        # Bank-style signed sum, negated = spending. Every displayed total reconciles.


@pytest.mark.parametrize("case", COMPARE_CASES, ids=[c["name"] for c in COMPARE_CASES])
def test_every_source_id_in_every_golden_case_opens(con, case):
    # Ticket 7 readiness: any source_result_id we hand out must open in explain_total.
    # A known $0 with no rows (Shopping in November) and a missing period both get None.
    if case.get("extra_fixture") == "gym":
        add_gym(con)
    got = call(con, "compare_periods", case["args"])
    for side in ("a", "b"):
        value = got[side]
        if value["source_result_id"] is None:
            assert value["evidence_ids"] == [] and value["excluded"] == []
            assert value["total_cents"] in (None, 0)
        else:
            x = explain_total(con, value["source_result_id"])
            assert -x.included_sum_cents == value["total_cents"]


def test_known_zero_has_no_dead_link(con):
    got = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01",
                          scope="category", name="Shopping")
    assert got.b.status == "partial" and got.b.total_cents == 0
    assert got.b.source_result_id is None


def test_comparison_result_id_resolves_to_both_periods(con):
    got = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01")
    x = explain_total(con, got.result_id)
    assert x.evidence_ids == ("T1", "T2", "T3", "T4", "T7")
    assert {(e.transaction_id, e.reason) for e in x.excluded} == {("T5", "transfer"), ("T6", "income")}
    assert -x.included_sum_cents == got.a.total_cents + got.b.total_cents


def test_trend_points_resolve_and_trend_id_resolves(con):
    got = category_trend(con, "Coffee", "2026-11-01", months=3)
    assert isinstance(got, TrendResult)
    for p in got.series:
        if p.source_result_id is None:
            assert p.total_cents in (None, 0) and p.evidence_ids == ()
        else:
            assert -explain_total(con, p.source_result_id).included_sum_cents == p.total_cents
    assert explain_total(con, got.result_id).evidence_ids == ("T1", "T2", "T7")


def test_trend_point_equals_comparison_of_same_month(con):
    trend = category_trend(con, "Coffee", "2026-11-01", months=2)
    comp = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01",
                           scope="category", name="Coffee")
    assert [p.total_cents for p in trend.series] == [comp.a.total_cents, comp.b.total_cents]
    assert [p.source_result_id for p in trend.series] == [comp.a.source_result_id, comp.b.source_result_id]


def test_correction_recomputes_and_changes_result_id(con):
    before = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01",
                             scope="category", name="Coffee")
    correct_classification(con, "T7", "transfer", "Transfer")   # user says T7 wasn't coffee
    after = compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01",
                            scope="category", name="Coffee")
    assert after.b.total_cents == 0 and after.delta_cents == -1200 and after.pct_change == "-100.0"
    assert after.result_id != before.result_id
    # Source data unchanged: only the correction columns moved.
    assert tuple(con.execute("SELECT amount_cents, predicted_type FROM transactions WHERE id='T7'").fetchone()) == (-600, "expense")


def test_same_question_same_data_same_result_id(con):
    r1 = call(con, "compare_periods", {"scope": "all", "a": OCT, "b": NOV})
    r2 = call(con, "compare_periods", {"b": NOV, "a": OCT})   # key order + default scope
    assert r1 == r2


# ---------------------------------------------------------------------------
# 4. Invalid arguments -> the ticket 3 error envelope
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("args", [
    {"scope": "category", "a": OCT, "b": NOV},                              # name missing
    {"scope": "merchant", "a": OCT, "b": NOV},
    {"scope": "all", "name": "Coffee", "a": OCT, "b": NOV},                 # name with all
    {"a": OCT, "b": OCT},                                                   # same period
    {"a": OCT, "b": {"start": "2026-10-15", "end": "2026-11-15"}},          # overlap
    {"scope": "weekly", "a": OCT, "b": NOV},                                # unknown scope
    {"a": OCT},                                                             # b missing
    {"a": OCT, "b": NOV, "currency": "EUR"},                                # extra key
    {"a": OCT, "b": {"start": "2026-12-01", "end": "2026-11-01"}},          # reversed period
])
def test_compare_invalid_args(con, args):
    env = error_of(con, "compare_periods", args)
    assert env["error"] == ERROR_INVALID_ARGS and env["tool"] == "compare_periods"


@pytest.mark.parametrize("args", [
    {"category": "Coffee", "end_month": "2026-11-04"},                      # not a month start
    {"category": "Coffee", "end_month": "2026-11-01", "months": 1},
    {"category": "Coffee", "end_month": "2026-11-01", "months": 25},
    {"category": "Coffee", "end_month": "2026-11-01", "months": 3.0},       # float
    {"category": "", "end_month": "2026-11-01"},
    {"end_month": "2026-11-01"},
])
def test_trend_invalid_args(con, args):
    env = error_of(con, "category_trend", args)
    assert env["error"] == ERROR_INVALID_ARGS and env["tool"] == "category_trend"


def test_python_path_raises_tool_error(con):
    with pytest.raises(ToolError) as exc:
        compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01", scope="category")
    assert exc.value.envelope["error"] == ERROR_INVALID_ARGS
    with pytest.raises(ToolError):
        category_trend(con, "Coffee", date(2026, 11, 4))


# ---------------------------------------------------------------------------
# 5. Registry
# ---------------------------------------------------------------------------

def test_new_tools_are_offered_after_the_first_five():
    names = [d["name"] for d in tool_definitions()]
    assert names == ["get_transactions", "merchant_summary", "category_summary", "explain_total",
                     "net_cash_flow", "compare_periods", "category_trend"]
    assert TOOLS["compare_periods"].result_model is CompareResult
    assert TOOLS["category_trend"].result_model is TrendResult
