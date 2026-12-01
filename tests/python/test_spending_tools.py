# tests/python/test_spending_tools.py
#
# Ticket CMP-1112-D2-03 (Gate 1): the spending tools end-to-end on a real (temporary)
# SQLite database: model-style JSON -> validate -> SQL -> compass/spending.py -> result
# + evidence -> explain_total.
# Acceptance criterion covered here: "Exact cents match golden fixtures."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_spending_tools.py (NEW file)
#   Tests:     compass/tools.py (handle_tool_call, net_cash_flow, category_totals, ...)
#              compass/evidence.py (_summary, _net_cash_flow, evidence rows)
#   Uses:      tests/python/fixtures/golden_spending.json  -> the expected outputs (ticket 4)
#              compass/seed_synthetic.py + synthetic_oct.json -> the T1-T7 database (ticket 2)
#              compass/db.py correct_classification        -> the repo's own "user fixes a type" path
#   Same setup style as test_evidence_ids.py (ticket 3): one fresh database per test.
#   Ticket 6 change (CMP-1114-D2-01): test_net_cash_flow_is_offered_to_the_model now checks
#   net_cash_flow is 5th (names[4]) instead of last, because ticket 6 appends two tools after
#   it. Nothing else in this file changed.
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_spending_tools.py
#
# WHY GOLDEN CASES LIVE IN JSON
#   A reviewer (Dev 1) can check every expected number in golden_spending.json against the
#   fixture by hand, without reading any Python. This file only RUNS the cases.

import json
from datetime import date
from pathlib import Path

import pytest

from compass.db import connect, correct_classification
from compass.seed_synthetic import load_fixture, seed
from compass.tool_contracts import (
    ERROR_INVALID_ARGS,
    SUMMARY_MAX_TOP_N,
    ToolError,
    tool_definitions,
)
from compass.tools import (
    category_summary,
    category_totals,
    explain_total,
    handle_tool_call,
    merchant_summary,
    net_cash_flow,
)

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden_spending.json"
CASES = json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]
# encoding="utf-8": Windows would otherwise read with cp1252.

OCT = (date(2026, 10, 1), date(2026, 11, 1))
NOV = (date(2026, 11, 1), date(2026, 12, 1))


@pytest.fixture
def con(tmp_path):
    """A brand-new database in a temp folder, seeded with T1-T7. Closed after the test."""
    c = connect(tmp_path / "compass_test.db")
    seed(c, load_fixture())
    yield c
    c.close()


def call(con, tool, args):
    """Call a tool the way the model does (JSON text in, dict out); fail if it errored."""
    result = handle_tool_call(con, tool, json.dumps(args))
    assert "error" not in result, result
    return result


def evidence_rows(con, result_id):
    """What was saved in the evidence table for one result, in saved order."""
    return [tuple(r) for r in con.execute(
        "SELECT transaction_id, role, reason FROM evidence WHERE owner_id = ? ORDER BY id",
        (result_id,))]


# ---------------------------------------------------------------------------
# 1. Golden fixture: exact cents for every case
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_golden_case(con, case):
    for fix in case["corrections"]:
        correct_classification(con, fix["id"], fix["type"], fix["category"])
        # The repo's own correction path: writes corrected_type/category, never the source row.
    got = call(con, case["tool"], case["args"])
    for key, want in case["expected"].items():
        actual = got["coverage"]["complete"] if key == "coverage_complete" else got[key]
        assert actual == want, f"{case['name']}: {key} = {actual!r}, expected {want!r}"
        # Exact equality on ints: 1733 must be 1733, not 1733.0 or "1733".


def test_golden_fixture_is_well_formed():
    names = [c["name"] for c in CASES]
    assert len(names) == len(set(names)) >= 15
    tools = {c["tool"] for c in CASES}
    assert tools == {"merchant_summary", "category_summary", "net_cash_flow"}


def _walk_values(node):
    """Every leaf value in a JSON-like structure."""
    if isinstance(node, dict):
        for v in node.values():
            yield from _walk_values(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk_values(v)
    else:
        yield node


def test_golden_expected_values_have_no_floats():
    # Someone typing 12.00 instead of 1200 in the JSON would otherwise "pass" by accident.
    assert not [v for c in CASES for v in _walk_values(c["expected"]) if isinstance(v, float)]


# ---------------------------------------------------------------------------
# 2. Evidence: every number opens into the rows that made it
# ---------------------------------------------------------------------------

def test_summary_evidence_reconciles_through_explain_total(con):
    r = category_summary(con, *OCT)
    receipts = explain_total(con, r.result_id)
    assert receipts.evidence_ids == r.evidence_ids
    assert receipts.excluded == r.excluded
    assert -receipts.included_sum_cents == r.total_spending_cents == 3700
    # included_sum is bank-signed (-3700); spending is reported positive.


def test_net_cash_flow_evidence_reconciles_through_explain_total(con):
    r = net_cash_flow(con, *OCT)
    receipts = explain_total(con, r.result_id)
    assert receipts.included_sum_cents == r.net_cents == 196300
    assert evidence_rows(con, r.result_id) == [
        ("T1", "included", None), ("T2", "included", None), ("T3", "included", None),
        ("T4", "included", None), ("T6", "included", None), ("T5", "excluded", "transfer"),
    ]


def test_line_evidence_adds_up_to_each_line(con):
    r = merchant_summary(con, *OCT)
    amounts = dict(con.execute("SELECT id, amount_cents FROM transactions"))
    for line in r.lines:
        assert -sum(amounts[t] for t in line.evidence_ids) == line.spending_cents
        assert line.spending_cents == line.gross_expense_cents - line.refunds_cents
        assert line.count == line.expense_count + line.refund_count == len(line.evidence_ids)


# ---------------------------------------------------------------------------
# 3. The typed Python functions (what the Streamlit app calls)
# ---------------------------------------------------------------------------

def test_category_totals_is_category_summary_with_every_line(con):
    totals = category_totals(con, *OCT)
    same = category_summary(con, *OCT, top_n=SUMMARY_MAX_TOP_N)
    assert totals == same                           # same result_id, same numbers
    assert [(l.key, l.spending_cents) for l in totals.lines] == [("Shopping", 2500), ("Coffee", 1200)]
    assert totals.lines_truncated is False


def test_top_n_hides_lines_but_never_shrinks_totals_or_counts(con):
    r = category_summary(con, *OCT, top_n=1)
    assert [l.key for l in r.lines] == ["Shopping"] and r.lines_truncated is True
    assert (r.total_spending_cents, r.expense_count, r.average_expense_cents) == (3700, 3, 1733)


def test_net_cash_flow_partial_month_is_flagged(con):
    r = net_cash_flow(con, *NOV)
    assert r.net_cents == -600
    assert r.coverage.complete is False             # the UI must say "partial", not "you lost $6"


def test_iso_text_dates_work_like_date_objects(con):
    assert net_cash_flow(con, "2026-10-01", "2026-11-01") == net_cash_flow(con, *OCT)


# ---------------------------------------------------------------------------
# 4. Invalid input: the ticket 3 error envelope, never a crash or a guessed number
# ---------------------------------------------------------------------------

def test_net_cash_flow_rejects_a_merchant_filter(con):
    got = handle_tool_call(con, "net_cash_flow",
                           '{"period": {"start": "2026-10-01", "end": "2026-11-01"}, "merchant": "Amazon"}')
    assert got["error"] == ERROR_INVALID_ARGS
    assert [d["loc"] for d in got["details"]] == [["merchant"]]


def test_net_cash_flow_rejects_a_backwards_period(con):
    with pytest.raises(ToolError) as exc:
        net_cash_flow(con, date(2026, 11, 1), date(2026, 10, 1))
    assert exc.value.envelope["error"] == ERROR_INVALID_ARGS
    assert exc.value.envelope["details"][0]["loc"] == ["period"]


def test_net_cash_flow_is_offered_to_the_model(con):
    names = [d["name"] for d in tool_definitions()]
    assert names[4] == "net_cash_flow"
    # Ticket 6: was names[-1]; compare_periods and category_trend are now appended after it,
    # so the check pins net_cash_flow's position (5th) instead of "last".
    assert names[:4] == ["get_transactions", "merchant_summary", "category_summary", "explain_total"]
    # The first four keep their ticket 3 order; the new tool is appended.


# ---------------------------------------------------------------------------
# 5. Safeguards: deterministic, read-only, corrections respected
# ---------------------------------------------------------------------------

def test_same_call_same_answer(con):
    a = call(con, "merchant_summary", {"period": {"start": "2026-10-01", "end": "2026-11-01"}})
    b = call(con, "merchant_summary", {"period": {"end": "2026-11-01", "start": "2026-10-01"}})
    assert a == b                                   # key order doesn't matter: same result_id too


def test_tools_never_change_source_rows(con):
    before = con.execute("SELECT * FROM transactions ORDER BY id").fetchall()
    category_summary(con, *OCT)
    merchant_summary(con, *OCT)
    net_cash_flow(con, *OCT)
    after = con.execute("SELECT * FROM transactions ORDER BY id").fetchall()
    assert [tuple(r) for r in before] == [tuple(r) for r in after]


def test_a_correction_changes_the_numbers_and_the_result_id(con):
    old = net_cash_flow(con, *OCT)
    correct_classification(con, "T3", "transfer", "Transfer")
    new = net_cash_flow(con, *OCT)
    assert (old.net_cents, new.net_cents) == (196300, 200300)
    assert old.result_id != new.result_id
    # The old result's evidence is still there and still explains the OLD number,
    # so a stale card can never borrow the new receipts.
    assert explain_total(con, old.result_id).included_sum_cents == 196300
