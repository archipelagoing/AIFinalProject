# compass/spending.py
#
# Ticket CMP-1112-D2-03 (Gate 1): core spending calculations.
# Scope from the ticket: "merchant/category totals, count, average and net recorded cash flow".
# Acceptance: "Exact cents match golden fixtures."
#
# WHAT THIS FILE IS
#   The deterministic finance engine behind the spending tools. It takes rows that have
#   already been read from the database and turns them into numbers:
#       rows  ->  spending total, expense count, average expense, refunds, per-merchant /
#                 per-category lines, and net recorded cash flow
#   Every number comes with the transaction IDs it was built from (evidence) and the
#   transaction IDs it left out, each with a reason (exclusions).
#
# WHAT THIS FILE IS NOT
#   - No SQL. Reading rows is compass/evidence.py's job (_period_rows).
#   - No Pydantic. Turning numbers into tool results is compass/evidence.py's job.
#   - No money rules of its own. Every rule comes from compass/money.py (ticket 1):
#       SPENDING_KINDS, spending_cents, net_cash_flow_cents, average_cents, kind_of.
#   Keeping it "pure" (rows in, numbers out, nothing else touched) means the golden tests
#   can check the arithmetic with plain Python lists, no database needed.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/spending.py (NEW file)
#   Uses:      compass/money.py      -> all money rules (ticket 1)
#              compass/contracts.py  -> validate_cents (rejects floats / out-of-range ints)
#   Used by:   compass/evidence.py   -> _summary() and _net_cash_flow() build tool results from it
#              tests/python/test_spending.py -> golden + edge-case tests, no database
#   Differs from compass/analytics.py: analytics.aggregate() works on the repo's Transaction
#              objects for one calendar month and has no counts/averages/evidence lists.
#              This file works on any [start, end) period and returns evidence with every number.
#              analytics.py is NOT changed; both follow the same rule
#              (spending = expenses - refunds; transfers and unknown never count).
#
# DEFINITIONS (also written into docs/money-conventions.md, as the guide asks)
#   spending          = -(sum of expense + refund amounts)             T1..T4 -> 3700
#                       positive = money spent, negative = "net refund"
#   gross expenses    = -(sum of expense amounts), refunds ignored    T1..T4 -> 5200
#   refunds           = sum of refund amounts                         T1..T4 -> 1500
#   expense count     = number of EXPENSE rows (refunds aren't visits) T1..T4 -> 3
#   refund count      = number of REFUND rows                         T1..T4 -> 1
#   transaction count = expense + refund rows (the evidence behind the total) -> 4
#   average expense   = gross expenses / expense count, ROUND_HALF_UP to the cent,
#                       None when there are no expenses               T1..T4 -> 1733
#                       (5200 / 3 = 1733.33 -> 1733)
#   net cash flow     = income + expenses + refunds; transfers and unknown left out
#                       October: 200000 - 575 - 625 - 4000 + 1500 = 196300
#
# WHY "AVERAGE EXPENSE" IS NOT spending / count
#   Amazon in October: T3 -4000 (expense), T4 +1500 (refund).
#       spending = 2500, but the one purchase was $40.00, so average expense = 4000.
#   Dividing net spending by visits would say "your average Amazon order is $25.00",
#   which never happened. People will ask about this row - the answer is this comment.
#
# THE SHARED FIXTURE (used in every example below)
#   T1 Oct 03 Starbucks  Coffee     -575    expense
#   T2 Oct 10 Starbucks  Coffee     -625    expense
#   T3 Oct 15 Amazon     Shopping  -4000    expense
#   T4 Oct 20 Amazon     Shopping  +1500    refund
#   T5 Oct 25 Transfer   Transfer -20000    transfer
#   T6 Oct 31 Paycheck   Income  +200000    income
#   T7 Nov 04 Starbucks  Coffee     -600    expense

from __future__ import annotations
# Type hints are kept as text, so "list[SpendingRow]" works before the class exists
# and on every Python version the repo supports.

from dataclasses import dataclass
# Same record style as the repo (contracts.Transaction, money.Txn): small, frozen dataclasses.

from typing import Iterable, Literal, Sequence
# Iterable = anything you can loop over once (list, tuple, generator).
# Sequence = list-like: can be looped over many times and indexed.
# Literal  = "only these exact strings", used for the group-by key.

from compass.contracts import validate_cents
# validate_cents(3700) -> 3700; validate_cents(37.0) -> ValueError.
# Every total leaving this file passes through it, so a float can never sneak out.

from compass.money import (
    SPENDING_KINDS,       # ("expense", "refund"): the only types that count as spending
    average_cents,        # average_cents(1225, 2) -> 613 (half-up); average_cents(0, 0) -> None
    kind_of,              # kind_of(row) -> "expense", whether .kind is text or an enum
    net_cash_flow_cents,  # income + expense + refund; transfer/unknown left out
    spending_cents,       # -(expense + refund amounts), as a positive number
)

CASH_FLOW_EXCLUDED_KINDS = ("transfer", "unknown")
# What net cash flow leaves out. Must agree with money.net_cash_flow_cents; a test checks
# both give the same number on the same rows, so the two can't drift apart.
#   transfer -> money moving between the user's own accounts: not in, not out
#   unknown  -> not classified yet; we don't guess, we disclose it

GroupKey = Literal["merchant", "category"]
# The two ways a summary can be grouped. A plain string field name is accepted only if it
# is one of these, so a typo like "categroy" fails loudly instead of grouping by nothing.


# ---------------------------------------------------------------------------
# Input record
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SpendingRow:
    """One transaction, as the spending calculations see it.

    Built by compass/evidence.py from one database row:
        transaction_details (effective type/category, i.e. the user's correction wins)
        JOIN transaction_merchants (clean merchant name, 'STARBUCKS #1234' -> 'Starbucks')

        SpendingRow(id="T1", posted_date="2026-10-03", kind="expense",
                    amount_cents=-575, merchant="Starbucks", category="Coffee")

    It has .kind and .amount_cents, so money.py's functions accept it directly.
    frozen=True: calculations can read a row but never change it (source data is never edited).
    """

    id: str
    posted_date: str      # ISO 'YYYY-MM-DD'; text order == date order
    kind: str             # effective type: expense | refund | income | transfer | unknown
    amount_cents: int     # signed, bank-style: money out is negative
    merchant: str         # clean merchant name from the alias rules
    category: str         # effective category


# ---------------------------------------------------------------------------
# Output records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SpendingStats:
    """Spending numbers for one group of rows (a whole period, one merchant or one category).

    Example - Amazon in October (T3 -4000 expense, T4 +1500 refund):
        total_spending_cents  = 2500        what you actually spent, net of the refund
        gross_expense_cents   = 4000        what you paid before any refund
        refunds_cents         = 1500        what came back
        expense_count         = 1           purchases (the refund is not a visit)
        refund_count          = 1
        transaction_count     = 2           rows behind the total (= len(evidence_ids))
        average_expense_cents = 4000        gross / expense_count; None if no expenses
        evidence_ids          = ("T3", "T4")

    Invariant (checked by tests): total_spending_cents == gross_expense_cents - refunds_cents.
    """

    total_spending_cents: int
    gross_expense_cents: int
    refunds_cents: int
    expense_count: int
    refund_count: int
    transaction_count: int
    average_expense_cents: int | None
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class SpendingLine:
    """One merchant or category and its numbers.

        SpendingLine(key="Coffee", stats=SpendingStats(total_spending_cents=1200, ...))
    """

    key: str
    stats: SpendingStats


@dataclass(frozen=True)
class CashFlowStats:
    """Net recorded cash flow for a set of rows.

    Example - October (T1..T6):
        income_cents   = 200000      T6
        spending_cents = 3700        T1..T4, net of the T4 refund (same number as spending)
        net_cents      = 196300      income - spending
        evidence_ids   = ("T1", "T2", "T3", "T4", "T6")
        excluded       = (("T5", "transfer"),)

    Invariant (checked by tests): net_cents == income_cents - spending_cents, and
    net_cents == money.net_cash_flow_cents(rows).
    "Recorded" = only what is in the data. Nothing is estimated for missing days; the
    caller attaches coverage so a partial month is never mistaken for a cheap month.
    """

    income_cents: int
    spending_cents: int
    net_cents: int
    income_count: int
    evidence_ids: tuple[str, ...]
    excluded: tuple[tuple[str, str], ...]   # (transaction_id, reason), in row order


# ---------------------------------------------------------------------------
# Splitting rows: what counts, what is left out (and why)
# ---------------------------------------------------------------------------

def split_for_spending(rows: Iterable[SpendingRow]) -> tuple[list[SpendingRow], list[tuple[str, str]]]:
    """Separate spending rows from everything else, keeping row order.

        split_for_spending([T1..T6])
            -> included [T1, T2, T3, T4]
               excluded [("T5", "transfer"), ("T6", "income")]

    The reason for an exclusion is simply the row's type, so the UI can say
    "1 transfer ($200.00) and 1 income ($2,000.00) not counted".
    """
    included: list[SpendingRow] = []
    excluded: list[tuple[str, str]] = []
    for row in rows:
        kind = kind_of(row)
        if kind in SPENDING_KINDS:
            included.append(row)
        else:
            excluded.append((row.id, kind))
    return included, excluded


def split_for_cash_flow(rows: Iterable[SpendingRow]) -> tuple[list[SpendingRow], list[tuple[str, str]]]:
    """Separate cash-flow rows (income, expense, refund) from transfers and unknown.

        split_for_cash_flow([T1..T6])
            -> included [T1, T2, T3, T4, T6]
               excluded [("T5", "transfer")]
    """
    included: list[SpendingRow] = []
    excluded: list[tuple[str, str]] = []
    for row in rows:
        kind = kind_of(row)
        if kind in CASH_FLOW_EXCLUDED_KINDS:
            excluded.append((row.id, kind))
        else:
            included.append(row)
    return included, excluded


# ---------------------------------------------------------------------------
# Spending numbers
# ---------------------------------------------------------------------------

def spending_stats(rows: Iterable[SpendingRow]) -> SpendingStats:
    """All spending numbers for a set of rows. Non-spending rows are ignored, not counted.

        spending_stats([T1, T2])        -> total 1200, count 2, average 600
        spending_stats([T3, T4])        -> total 2500, expense_count 1, average 4000
        spending_stats([T4])            -> total -1500 (net refund), count 0, average None
        spending_stats([])              -> total 0, count 0, average None   (not an error)
        spending_stats([T5, T6])        -> total 0, count 0 (both are excluded types)

    All sums are Python ints over integer cents. No SQL SUM/AVG (AVG returns a float,
    SUM over no rows returns NULL), no float anywhere.
    """
    included, _ = split_for_spending(rows)
    # The exclusions are reported by the caller (once, for the whole period),
    # so here we only need the rows that count.
    expenses = [r for r in included if kind_of(r) == "expense"]
    refunds = [r for r in included if kind_of(r) == "refund"]

    gross = validate_cents(-sum(r.amount_cents for r in expenses))
    # Expenses are negative in the bank's sign, so minus their sum is positive.
    # T1 + T2 + T3 = -575 - 625 - 4000 = -5200 -> gross 5200.
    back = validate_cents(sum(r.amount_cents for r in refunds))
    # Refunds are already positive: T4 -> 1500.
    total = validate_cents(spending_cents(included))
    # money.py's own rule, not re-implemented here: -(expense + refund) = 5200 - 1500 = 3700.

    return SpendingStats(
        total_spending_cents=total,
        gross_expense_cents=gross,
        refunds_cents=back,
        expense_count=len(expenses),
        refund_count=len(refunds),
        transaction_count=len(included),
        average_expense_cents=average_cents(gross, len(expenses)),
        # money.average_cents: Decimal division, ROUND_HALF_UP, None for zero items.
        # 1225 / 2 = 612.5 -> 613 (half-up), not 612 (Python round() would give 612).
        evidence_ids=tuple(r.id for r in included),
    )


def _key_of(row: SpendingRow, group_by: GroupKey) -> str:
    """The group a row belongs to: its merchant or its category.

        _key_of(T1, "merchant") -> "Starbucks"
        _key_of(T1, "category") -> "Coffee"
        _key_of(T1, "amount")   -> ValueError (only the two GroupKey values are allowed)
    """
    if group_by == "merchant":
        return row.merchant
    if group_by == "category":
        return row.category
    raise ValueError(f"group_by must be 'merchant' or 'category', not {group_by!r}")


def group_spending(rows: Iterable[SpendingRow], group_by: GroupKey) -> list[SpendingLine]:
    """Spending per merchant or per category, biggest spender first.

        group_spending([T1..T6], "category")
            -> [SpendingLine("Shopping", total 2500, T3 T4),
                SpendingLine("Coffee",   total 1200, T1 T2)]
           (T5 transfer and T6 income are not spending, so they form no line)

    Order: highest total_spending_cents first; ties sorted by name, so the same data
    always gives the same order (and the same result_id and evidence order).
    A net-refund line (negative total) sorts after every positive line.
    Rows inside a line keep their incoming order (posted_date, id from the SQL).
    """
    included, _ = split_for_spending(rows)
    groups: dict[str, list[SpendingRow]] = {}
    for row in included:
        groups.setdefault(_key_of(row, group_by), []).append(row)
        # setdefault: start an empty list the first time a key is seen, then add to it.
        # Dicts keep insertion order, but we sort below anyway - never rely on it.
    lines = [SpendingLine(key=k, stats=spending_stats(g)) for k, g in groups.items()]
    lines.sort(key=lambda line: (-line.stats.total_spending_cents, line.key))
    # -total -> biggest first; line.key -> alphabetical tie-break.
    return lines


# ---------------------------------------------------------------------------
# Net recorded cash flow
# ---------------------------------------------------------------------------

def cash_flow_stats(rows: Iterable[SpendingRow]) -> CashFlowStats:
    """Net recorded cash flow for a set of rows (usually one period).

        cash_flow_stats([T1..T6]) -> income 200000, spending 3700, net 196300,
                                     evidence T1 T2 T3 T4 T6, excluded T5 transfer
        cash_flow_stats([])       -> all zero, nothing excluded (not an error)

    A month with only a transfer -> net 0, evidence (), excluded (("T5","transfer"),).
    """
    rows = list(rows)
    # Materialize once: the rows are walked several times below, and a generator
    # would be empty after the first walk.
    included, excluded = split_for_cash_flow(rows)
    income = [r for r in included if kind_of(r) == "income"]

    income_total = validate_cents(sum(r.amount_cents for r in income))
    spent = validate_cents(spending_cents(included))
    # spending_cents ignores the income rows on its own (only expense/refund count).
    net = validate_cents(net_cash_flow_cents(included))
    # money.py's rule again. Passing `included` or `rows` gives the same number,
    # because net_cash_flow_cents also drops transfer/unknown itself.

    if net != income_total - spent:
        # Can only happen if money.py's rules and this file's split ever disagree.
        # Fail loudly: a wrong number must never be shown.
        raise AssertionError(f"cash flow does not reconcile: {net} != {income_total} - {spent}")

    return CashFlowStats(
        income_cents=income_total,
        spending_cents=spent,
        net_cents=net,
        income_count=len(income),
        evidence_ids=tuple(r.id for r in included),
        excluded=tuple(excluded),
    )


# ---------------------------------------------------------------------------
# Small helper for the overview / UI
# ---------------------------------------------------------------------------

def totals_by_key(lines: Sequence[SpendingLine]) -> dict[str, int]:
    """{key: total_spending_cents}, in the lines' order. Handy for the overview card.

        totals_by_key(group_spending(october, "category")) -> {"Shopping": 2500, "Coffee": 1200}
    """
    return {line.key: line.stats.total_spending_cents for line in lines}
