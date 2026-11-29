# tests/python/test_spending.py
#
# Ticket CMP-1112-D2-03 (Gate 1): tests for compass/spending.py - the arithmetic alone,
# on plain Python rows. No database, no Pydantic, so a failure here is always a math bug.
# (test_spending_tools.py runs the same numbers end-to-end through SQLite and the tools.)
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_spending.py (NEW file)
#   Tests:     compass/spending.py
#   Uses:      compass/money.py (ticket 1) - to prove spending.py agrees with its rules
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_spending.py
#
# THE FIXTURE (same T1-T7 as every Dev 2 ticket)
#   T1 Oct 03 Starbucks  Coffee     -575    expense
#   T2 Oct 10 Starbucks  Coffee     -625    expense
#   T3 Oct 15 Amazon     Shopping  -4000    expense
#   T4 Oct 20 Amazon     Shopping  +1500    refund
#   T5 Oct 25 Transfer   Transfer -20000    transfer
#   T6 Oct 31 Paycheck   Income  +200000    income
#   T7 Nov 04 Starbucks  Coffee     -600    expense

import random
# Only for the reconciliation test at the bottom: many random row sets, FIXED seed,
# so the "random" data is the same on every run and every machine.

from dataclasses import replace
# replace(row, kind="unknown") -> a copy of a frozen row with one field changed.

import pytest

from compass.contracts import TransactionType
from compass.money import net_cash_flow_cents, spending_cents
from compass.spending import (
    CASH_FLOW_EXCLUDED_KINDS,
    SpendingRow,
    cash_flow_stats,
    group_spending,
    spending_stats,
    split_for_cash_flow,
    split_for_spending,
    totals_by_key,
)

T1 = SpendingRow("T1", "2026-10-03", "expense", -575, "Starbucks", "Coffee")
T2 = SpendingRow("T2", "2026-10-10", "expense", -625, "Starbucks", "Coffee")
T3 = SpendingRow("T3", "2026-10-15", "expense", -4000, "Amazon", "Shopping")
T4 = SpendingRow("T4", "2026-10-20", "refund", 1500, "Amazon", "Shopping")
T5 = SpendingRow("T5", "2026-10-25", "transfer", -20000, "Transfer to Savings", "Transfer")
T6 = SpendingRow("T6", "2026-10-31", "income", 200000, "Paycheck", "Income")
T7 = SpendingRow("T7", "2026-11-04", "expense", -600, "Starbucks", "Coffee")
OCTOBER = [T1, T2, T3, T4, T5, T6]
# What the SQL returns for [2026-10-01, 2026-11-01): ordered by posted_date, id; T7 is outside.


# ---------------------------------------------------------------------------
# Splitting
# ---------------------------------------------------------------------------

def test_split_for_spending_keeps_order_and_gives_reasons():
    included, excluded = split_for_spending(OCTOBER)
    assert [r.id for r in included] == ["T1", "T2", "T3", "T4"]
    assert excluded == [("T5", "transfer"), ("T6", "income")]


def test_split_for_cash_flow_keeps_income_drops_transfer():
    included, excluded = split_for_cash_flow(OCTOBER)
    assert [r.id for r in included] == ["T1", "T2", "T3", "T4", "T6"]
    assert excluded == [("T5", "transfer")]


def test_unknown_is_excluded_from_both_with_its_reason():
    rows = [T1, replace(T2, kind="unknown")]
    assert split_for_spending(rows)[1] == [("T2", "unknown")]
    assert split_for_cash_flow(rows)[1] == [("T2", "unknown")]


def test_cash_flow_exclusions_agree_with_money_py():
    # money.net_cash_flow_cents hard-codes ("transfer", "unknown"); if either side
    # changes alone, these two would silently disagree. Check with one row of each type.
    rows = [SpendingRow(f"X{i}", "2026-10-01", t.value, 100 if t.value != "expense" else -100, "M", "C")
            for i, t in enumerate(TransactionType)]
    included, _ = split_for_cash_flow(rows)
    assert sum(r.amount_cents for r in included) == net_cash_flow_cents(rows)
    assert set(CASH_FLOW_EXCLUDED_KINDS) == {"transfer", "unknown"}


# ---------------------------------------------------------------------------
# spending_stats: the golden rows from the Week 1 guide's expected-outputs table
# ---------------------------------------------------------------------------

def test_starbucks_october():
    s = spending_stats([T1, T2])
    assert (s.total_spending_cents, s.expense_count, s.average_expense_cents) == (1200, 2, 600)
    assert s.evidence_ids == ("T1", "T2")


def test_amazon_october_refund_nets_total_but_not_average():
    s = spending_stats([T3, T4])
    assert s.total_spending_cents == 2500        # $40.00 - $15.00 refund
    assert s.gross_expense_cents == 4000
    assert s.refunds_cents == 1500
    assert s.expense_count == 1                  # the refund is not a visit
    assert s.refund_count == 1
    assert s.transaction_count == 2
    assert s.average_expense_cents == 4000       # NOT 2500: the one purchase was $40.00


def test_whole_october_ignores_transfer_and_income():
    s = spending_stats(OCTOBER)
    assert s.total_spending_cents == 3700
    assert s.gross_expense_cents == 5200
    assert s.expense_count == 3
    assert s.average_expense_cents == 1733       # 5200 / 3 = 1733.33 -> 1733
    assert s.evidence_ids == ("T1", "T2", "T3", "T4")


def test_empty_is_zero_and_null_average_not_an_error():
    s = spending_stats([])
    assert (s.total_spending_cents, s.expense_count, s.average_expense_cents) == (0, 0, None)
    assert s.evidence_ids == ()


def test_only_excluded_rows_is_like_empty():
    s = spending_stats([T5, T6])
    assert (s.total_spending_cents, s.transaction_count, s.average_expense_cents) == (0, 0, None)


def test_refund_only_is_a_net_refund_with_no_average():
    s = spending_stats([T4])
    assert s.total_spending_cents == -1500       # shown as "net refund $15.00" by money.spending_label
    assert s.expense_count == 0
    assert s.average_expense_cents is None


@pytest.mark.parametrize("amounts, expected", [
    ([-625, -600], 613),          # 612.5 -> 613: half-up, not banker's 612
    ([-575, -4000], 2288),        # 2287.5 -> 2288
    ([-100, -100, -101], 100),    # 100.33 -> 100
    ([-100, -101, -101], 101),    # 100.67 -> 101
    ([-1], 1),
])
def test_average_rounds_half_up(amounts, expected):
    rows = [SpendingRow(f"X{i}", "2026-10-01", "expense", a, "M", "C") for i, a in enumerate(amounts)]
    assert spending_stats(rows).average_expense_cents == expected


def test_float_amount_is_rejected_not_summed():
    # A float that slipped past the database must fail loudly, never become a total.
    bad = replace(T1, amount_cents=-5.75)
    with pytest.raises(ValueError):
        spending_stats([bad])


def test_enum_kinds_work_like_text_kinds():
    # money.kind_of accepts TransactionType enums too (repo Transaction objects use them).
    rows = [replace(T1, kind=TransactionType.EXPENSE), replace(T4, kind=TransactionType.REFUND)]
    assert spending_stats(rows).total_spending_cents == 575 - 1500


# ---------------------------------------------------------------------------
# group_spending
# ---------------------------------------------------------------------------

def test_group_by_category_biggest_first():
    lines = group_spending(OCTOBER, "category")
    assert totals_by_key(lines) == {"Shopping": 2500, "Coffee": 1200}
    assert [line.key for line in lines] == ["Shopping", "Coffee"]
    assert lines[1].stats.evidence_ids == ("T1", "T2")


def test_group_by_merchant_never_makes_lines_for_excluded_rows():
    keys = [line.key for line in group_spending(OCTOBER, "merchant")]
    assert keys == ["Amazon", "Starbucks"]      # no "Transfer to Savings", no "Paycheck"


def test_ties_are_broken_by_name_whatever_the_input_order():
    a = SpendingRow("A", "2026-10-01", "expense", -500, "Zed", "C")
    b = SpendingRow("B", "2026-10-02", "expense", -500, "Abe", "C")
    assert [l.key for l in group_spending([a, b], "merchant")] == ["Abe", "Zed"]
    assert [l.key for l in group_spending([b, a], "merchant")] == ["Abe", "Zed"]


def test_net_refund_line_sorts_last():
    lines = group_spending([T1, T4], "category")
    assert [(l.key, l.stats.total_spending_cents) for l in lines] == [("Coffee", 575), ("Shopping", -1500)]


def test_bad_group_key_fails_loudly():
    with pytest.raises(ValueError):
        group_spending(OCTOBER, "categroy")


def test_lines_add_up_to_the_total():
    lines = group_spending(OCTOBER, "merchant")
    assert sum(l.stats.total_spending_cents for l in lines) == spending_stats(OCTOBER).total_spending_cents


# ---------------------------------------------------------------------------
# cash_flow_stats
# ---------------------------------------------------------------------------

def test_october_net_cash_flow():
    c = cash_flow_stats(OCTOBER)
    assert (c.income_cents, c.spending_cents, c.net_cents) == (200000, 3700, 196300)
    assert c.income_count == 1
    assert c.evidence_ids == ("T1", "T2", "T3", "T4", "T6")
    assert c.excluded == (("T5", "transfer"),)


def test_cash_flow_empty_and_transfer_only():
    assert cash_flow_stats([]).net_cents == 0
    only_transfer = cash_flow_stats([T5])
    assert only_transfer.net_cents == 0
    assert only_transfer.evidence_ids == ()
    assert only_transfer.excluded == (("T5", "transfer"),)


def test_cash_flow_accepts_a_generator():
    # evidence.py passes a generator; it must not be "used up" after the first pass.
    assert cash_flow_stats(r for r in OCTOBER).net_cents == 196300


# ---------------------------------------------------------------------------
# Reconciliation: every number ties back to the rows, on many random inputs
# ---------------------------------------------------------------------------

def _random_rows(rng: random.Random, n: int) -> list[SpendingRow]:
    """n random rows that obey the repo's sign rules (expense < 0, income/refund > 0)."""
    rows = []
    for i in range(n):
        kind = rng.choice(["expense", "expense", "expense", "refund", "income", "transfer", "unknown"])
        size = rng.randint(1, 500_000)
        amount = -size if kind == "expense" else size if kind in ("income", "refund") else rng.choice([-size, size])
        rows.append(SpendingRow(f"R{i}", f"2026-10-{rng.randint(1, 31):02d}", kind, amount,
                                rng.choice(["Starbucks", "Amazon", "Deli"]),
                                rng.choice(["Coffee", "Shopping", "Food"])))
    return rows


@pytest.mark.parametrize("seed", range(50))
def test_every_number_reconciles_to_source_rows(seed):
    # The ticket's safeguard: "every displayed number must reconcile to source transactions
    # or disclose exclusions". Checked as invariants on 50 random data sets.
    rng = random.Random(seed)
    rows = _random_rows(rng, rng.randint(0, 40))
    # 0 to 40 rows, so the empty case is covered too.
    by_id = {r.id: r for r in rows}
    s = spending_stats(rows)
    _, excluded = split_for_spending(rows)

    # 1. Every row is either evidence or excluded - exactly once.
    assert sorted(list(s.evidence_ids) + [tid for tid, _ in excluded]) == sorted(by_id)
    # 2. The total is exactly the signed sum of its evidence, and agrees with money.py.
    assert s.total_spending_cents == -sum(by_id[t].amount_cents for t in s.evidence_ids)
    assert s.total_spending_cents == spending_cents(rows)
    # 3. Gross minus refunds is the total; counts add up.
    assert s.total_spending_cents == s.gross_expense_cents - s.refunds_cents
    assert s.transaction_count == s.expense_count + s.refund_count == len(s.evidence_ids)
    # 4. Lines partition the total (by merchant AND by category).
    for key in ("merchant", "category"):
        lines = group_spending(rows, key)
        assert sum(l.stats.total_spending_cents for l in lines) == s.total_spending_cents
        assert sorted(t for l in lines for t in l.stats.evidence_ids) == sorted(s.evidence_ids)
    # 5. Cash flow: net = income - spending = money.py's rule; transfers/unknown disclosed.
    c = cash_flow_stats(rows)
    assert c.net_cents == c.income_cents - c.spending_cents == net_cash_flow_cents(rows)
    assert c.net_cents == sum(by_id[t].amount_cents for t in c.evidence_ids)
    assert {r for _, r in c.excluded} <= {"transfer", "unknown"}
    # 6. Same rows -> same answer (deterministic).
    assert spending_stats(rows) == s and group_spending(rows, "merchant") == group_spending(rows, "merchant")
