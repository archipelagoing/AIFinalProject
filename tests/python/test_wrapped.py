# tests/python/test_wrapped.py
#
# Ticket CMP-1119-D2-05 (Gate 3 exit): Wrapped metrics tests.
# Scope: "Golden tests for MoM, share, streak, ranking, refunds and chart scale."
# Acceptance: "100% of golden arithmetic cases pass."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_wrapped.py (NEW file)
#   Tests:     compass/wrapped.py (ticket 13)
#   Data:      fixtures/synthetic_oct.json (T1-T7), fixtures/synthetic_sep.json (S1-S4),
#              fixtures/wrapped_golden.json (expected values, worked out by hand)
#
# LAYOUT
#   1. One parametrized test runs every golden case (fresh database per case).
#   2. Meta tests stop the suite from silently shrinking (ops covered, ids unique, no floats).
#   3. Invariants: shares never exceed 100%, axes include 0, partial warnings travel.
#   4. Reconciliation with tickets 4/5/7 (overview + X-Ray) and coverage of tickets 9-12.
#   5. Corrections: source data protected, data_version moves, period status unchanged.

import json
import random
import sqlite3
from decimal import Decimal
from pathlib import Path

import pytest

from compass import overview, wrapped, xray
from compass.analytics import LedgerRow, ledger
from compass.db import connect
from compass.evidence import data_version
from compass.seed_synthetic import load_fixture, seed

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOLDEN_PATH = FIXTURES / "wrapped_golden.json"
GOLDEN = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
CASES = GOLDEN["cases"]
GUIDE_IDS = set(range(1, 13))       # the 12 cases in the Week 2 guide's table
DEV1_FIRST_ID = 100                 # ids 100+ are reserved for Dev 1 (risk partner)
SCOPE_OPS = {"mom_change", "category_shares", "longest_streak", "top_merchants",
             "refund_summary", "chart_scale"}   # the six metrics the guide names


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_db(folder: Path) -> sqlite3.Connection:
    """T1-T7 (October full, November partial) + S1-S4 (September full)."""
    con = connect(folder / "compass_wrapped.db")
    seed(con, load_fixture())
    seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    return con


@pytest.fixture
def con(tmp_path):
    c = make_db(tmp_path)
    yield c
    c.close()


def rows_of(raw) -> list[LedgerRow]:
    return [LedgerRow(i, d, k, cat, m, cents) for i, d, k, cat, m, cents in raw]


def _jsonish(value):
    """Tuples -> lists and Decimal -> str, so a result compares with the JSON by plain ==."""
    if isinstance(value, tuple):
        return [_jsonish(v) for v in value]
    if isinstance(value, list):
        return [_jsonish(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonish(v) for k, v in value.items()}
    if isinstance(value, Decimal):
        return str(value)
    return value


def _rows_for(case, db):
    if "rows" in case:
        return rows_of(case["rows"])
    rows, _status = wrapped.month_rows(db, case["month"])
    return rows


def _mom(case, db):
    if "months" in case:
        return wrapped.mom_for_months(db, *case["months"])
    prev_status, curr_status = case["statuses"]
    return wrapped.mom_change(rows_of(case["prev_rows"]), rows_of(case["curr_rows"]),
                              prev_status, curr_status)


OPS = {
    "mom_change": _mom,
    "category_shares": lambda case, db: wrapped.category_shares(_rows_for(case, db)),
    "longest_streak": lambda case, db: wrapped.longest_streak(_rows_for(case, db)),
    "top_merchants": lambda case, db: wrapped.top_merchants(_rows_for(case, db)),
    "refund_summary": lambda case, db: wrapped.refund_summary(_rows_for(case, db)),
    "chart_scale": lambda case, db: wrapped.chart_scale(case["values"]),
    "spending_total": lambda case, db: wrapped.spending_total(_rows_for(case, db)),
}


def needs_db(case) -> bool:
    return "month" in case or "months" in case or "setup_sql" in case


def run_case(case, folder: Path):
    """Apply setup_sql to a fresh database, run the op, return a JSON-shaped result."""
    if case["op"] not in OPS:
        pytest.fail(f"case {case['id']} uses unknown op {case['op']!r}")
    db = make_db(folder) if needs_db(case) else None
    try:
        for sql in case.get("setup_sql", []):
            db.execute(sql)
        return _jsonish(OPS[case["op"]](case, db))
    finally:
        if db is not None:
            db.close()


# ---------------------------------------------------------------------------
# 1. Every golden case
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", CASES, ids=[f"{c['id']:03d}_{c['name']}" for c in CASES])
def test_golden_case(case, tmp_path):
    actual = run_case(case, tmp_path)
    assert actual == case["expected"], (
        f"case {case['id']} {case['name']}\n  expected {case['expected']}\n  actual   {actual}\n"
        f"  math     {case['math']}")


# ---------------------------------------------------------------------------
# 2. Meta tests: the suite can't shrink or drift silently
# ---------------------------------------------------------------------------

def test_every_op_has_a_case_and_every_case_op_exists():
    used = {c["op"] for c in CASES}
    assert used == set(OPS)
    assert SCOPE_OPS <= used


def test_case_ids_unique_integers_and_guide_table_complete():
    ids = [c["id"] for c in CASES]
    assert all(isinstance(i, int) and not isinstance(i, bool) for i in ids)
    assert len(ids) == len(set(ids))
    assert GUIDE_IDS <= set(ids), "a case from the Week 2 guide table is missing"


def test_dev1_range_is_only_used_by_dev1():
    for c in CASES:
        if c["id"] >= DEV1_FIRST_ID:
            assert c["author"].startswith("dev1"), c


def test_every_case_has_name_author_and_hand_math():
    for c in CASES:
        assert c["name"] and c["author"] and c["math"], c["id"]
        assert "expected" in c, c["id"]


def test_golden_file_contains_no_floats():
    def no_float(text):
        raise AssertionError(f"float {text!r} in wrapped_golden.json; use cents or a string")
    json.loads(GOLDEN_PATH.read_text(encoding="utf-8"), parse_float=no_float)


def test_correction_sql_only_touches_override_columns():
    for c in CASES:
        for sql in c.get("setup_sql", []):
            assert sql.startswith("UPDATE transactions SET corrected_"), (c["id"], sql)
            set_part = sql.split(" SET ", 1)[1].split(" WHERE ", 1)[0]
            columns = {p.split("=")[0].strip() for p in set_part.split(",")}
            assert columns <= {"corrected_type", "corrected_category"}, (c["id"], columns)


def test_unknown_op_fails_loudly(tmp_path):
    with pytest.raises(pytest.fail.Exception):
        run_case({"id": 0, "op": "made_up", "values": []}, tmp_path)


# ---------------------------------------------------------------------------
# 3. Invariants
# ---------------------------------------------------------------------------

SHARE_CASES = [c for c in CASES if c["op"] == "category_shares"]


@pytest.mark.parametrize("case", SHARE_CASES, ids=[c["name"] for c in SHARE_CASES])
def test_shares_never_exceed_100_and_unrounded_sum_is_exact(case, tmp_path):
    db = make_db(tmp_path) if needs_db(case) else None
    for sql in case.get("setup_sql", []):
        db.execute(sql)
    rows = _rows_for(case, db)
    nets = wrapped.category_nets(rows)
    shares = wrapped.category_shares(rows)
    positive = [v for v in nets.values() if v > 0]
    shown = [Decimal(s) for s in shares.values() if s is not None]
    assert all(Decimal(0) < s <= Decimal(100) for s in shown)
    assert len(shown) == len(positive)               # net-refund / zero categories get no share
    if positive:
        unrounded = sum(Decimal(v) * 100 / sum(positive) for v in positive)
        assert unrounded.quantize(Decimal("0.000001")) == Decimal(100)
        # Each share is rounded on its own: at most 0.05 off each -> drift bounded by count.
        assert abs(sum(shown) - 100) <= Decimal("0.05") * len(shown)
    if db is not None:
        db.close()


@pytest.mark.parametrize("values", [c["values"] for c in CASES if c["op"] == "chart_scale"]
                         + [[1], [0], [-5, -10], [10_000_000, -1]])
def test_chart_axis_always_includes_zero(values):
    low, high = wrapped.chart_scale(values)
    assert low <= 0 <= high
    assert all(low <= v <= high for v in values)


@pytest.mark.parametrize("bad", [[1.5], ["100"], [True], [None]])
def test_chart_scale_rejects_non_cents(bad):
    with pytest.raises(ValueError):
        wrapped.chart_scale(bad)


def test_partial_month_warning_travels_with_the_number(con):
    result = wrapped.mom_for_months(con, "2026-10", "2026-11")
    assert result["pct"] == "-83.8"
    assert result["warnings"] == ["partial_period"]


def test_every_metric_handles_empty_input():
    assert wrapped.spending_total([]) == 0
    assert wrapped.category_nets([]) == {}
    assert wrapped.category_shares([]) == {}
    assert wrapped.longest_streak([]) == 0
    assert wrapped.top_merchants([]) == []
    assert wrapped.refund_summary([]) == {"total_cents": 0, "count": 0, "evidence_ids": []}
    assert wrapped.chart_scale([]) == (0, 0)
    assert wrapped.mom_change([], [], "missing", "missing")["delta_cents"] is None


def test_top_merchants_n_must_be_positive():
    with pytest.raises(ValueError):
        wrapped.top_merchants([], n=0)


def test_input_order_does_not_change_any_metric(con):
    rows, _ = wrapped.month_rows(con, "2026-10")
    shuffled = rows[:]
    random.Random(13).shuffle(shuffled)
    for fn in (wrapped.category_shares, wrapped.longest_streak, wrapped.top_merchants,
               wrapped.refund_summary, wrapped.spending_total):
        assert fn(shuffled) == fn(rows), fn.__name__


def test_transfer_income_unknown_never_counted():
    rows = rows_of([
        ["X1", "2026-11-01", "transfer", "Transfer", "Bank", -20000],
        ["X2", "2026-11-02", "income", "Income", "Employer", 200000],
        ["X3", "2026-11-03", "unknown", "Misc", "Mystery", -999],
        ["X4", "2026-11-04", "expense", "Coffee", "Cafe", -500],
    ])
    assert wrapped.spending_total(rows) == 500
    assert wrapped.category_shares(rows) == {"Coffee": "100.0"}
    assert wrapped.longest_streak(rows) == 1
    assert [m["merchant"] for m in wrapped.top_merchants(rows)] == ["Cafe"]
    assert wrapped.refund_summary(rows)["count"] == 0


def test_wrapped_metrics_bundle_is_json_safe_and_carries_status(con):
    oct_ = wrapped.wrapped_metrics(con, "2026-10", prev_month="2026-09")
    assert oct_["status"] == "full"
    assert oct_["spending_cents"] == 3700
    assert oct_["mom"]["pct"] == "-56.7"
    assert json.loads(json.dumps(oct_, sort_keys=True)) == oct_
    nov = wrapped.wrapped_metrics(con, "2026-11")
    assert nov["status"] == "partial"
    march = wrapped.wrapped_metrics(con, "2026-03")
    assert march["status"] == "missing" and march["spending_cents"] is None


# ---------------------------------------------------------------------------
# 4. Reconciliation with earlier tickets, and coverage of tickets 9-12
# ---------------------------------------------------------------------------

def test_october_reconciles_with_overview_and_xray(con):
    rows, _ = wrapped.month_rows(con, "2026-10")
    data = overview.build_overview(con, "2026-10")
    nets = wrapped.category_nets(rows)
    total = wrapped.spending_total(rows)
    assert total == sum(nets.values()) == data["spending_cents"] == 3700
    assert nets == {r["category"]: r["spending_cents"] for r in data["categories"]}
    merchants = {m["merchant"]: m["net_cents"] for m in wrapped.top_merchants(rows)}
    assert merchants == {r["merchant"]: r["spending_cents"] for r in data["merchants"]}
    for target in xray.overview_targets(data):
        if target["key"] == "spending" or target["key"].startswith("category:"):
            got = xray.build_xray(con, target)["reconciliation"]["sum_included_cents"]
            expected = total if target["key"] == "spending" else nets[target["key"].split(":", 1)[1]]
            assert got == expected, target["key"]


def test_evidence_ids_resolve_to_the_month(con):
    rows, _ = wrapped.month_rows(con, "2026-10")
    by_id = {r.id: r for r in rows}
    evidence = [i for m in wrapped.top_merchants(rows) for i in m["evidence_ids"]]
    evidence += wrapped.refund_summary(rows)["evidence_ids"]
    assert evidence and all(i in by_id for i in evidence)
    for m in wrapped.top_merchants(rows):     # each number re-derives from its own evidence rows
        assert -sum(by_id[i].amount_cents for i in m["evidence_ids"]) == m["net_cents"]


@pytest.mark.parametrize("ticket, name", [(9, "golden_insights.json"), (10, "golden_what_if.json"),
                                          (11, "golden_guess.json"), (12, "golden_awards.json")])
def test_wrapped_suite_covers_tickets_9_to_12(ticket, name):
    """Definition of success: every Wrapped metric in tickets 9-12 is covered by a golden case.

    Those golden files are run by their own test files (test_insights, test_what_if, test_guess,
    test_awards); this check makes sure none of them disappears from the Wrapped suite.
    """
    path = FIXTURES / name
    assert path.exists(), f"ticket {ticket} golden file missing: {name}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data, f"ticket {ticket} golden file is empty"
    assert (FIXTURES.parent / f"test_{name[len('golden_'):-len('.json')]}.py").exists()


# ---------------------------------------------------------------------------
# 5. Corrections: source data protected, recompute is live
# ---------------------------------------------------------------------------

def test_source_columns_cannot_be_updated(con):
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE transactions SET amount_cents = -1 WHERE id = 'T3'")
    assert con.execute("SELECT amount_cents FROM transactions WHERE id = 'T3'").fetchone()[0] == -4000


def test_correction_changes_data_version_and_restore_brings_it_back(con):
    before = data_version(con)
    con.execute("UPDATE transactions SET corrected_category = 'Gifts' WHERE id = 'T3'")
    assert data_version(con) != before
    con.execute("UPDATE transactions SET corrected_category = NULL WHERE id = 'T3'")
    assert data_version(con) == before


def test_correction_does_not_change_period_status(con):
    con.execute("UPDATE transactions SET corrected_type = 'transfer' WHERE id = 'T3'")
    _, status = wrapped.month_rows(con, "2026-10")
    assert status == "full"


def test_recompute_is_live_not_cached(con):
    start, end = overview.month_period("2026-10")
    assert wrapped.category_shares(ledger(con, start, end)) == {"Coffee": "32.4", "Shopping": "67.6"}
    con.execute("UPDATE transactions SET corrected_category = 'Gifts' WHERE id = 'T3'")
    assert wrapped.category_shares(ledger(con, start, end))["Gifts"] == "76.9"
    con.execute("UPDATE transactions SET corrected_category = NULL WHERE id = 'T3'")
    assert wrapped.category_shares(ledger(con, start, end)) == {"Coffee": "32.4", "Shopping": "67.6"}


def test_wrapped_module_is_float_guarded():
    guard = (Path(__file__).resolve().parent / "test_no_floats.py").read_text(encoding="utf-8")
    assert '"compass/wrapped.py"' in guard
