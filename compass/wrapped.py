# compass/wrapped.py
#
# Ticket CMP-1119-D2-05 (Gate 3 exit, Wrapped Alpha): Wrapped metrics tests.
# Scope: "Golden tests for MoM, share, streak, ranking, refunds and chart scale."
# Acceptance: "100% of golden arithmetic cases pass."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/wrapped.py (NEW file)
#   Uses:      compass/analytics.py  -> ledger() / LedgerRow (shared Week 2 helper, ticket 9)
#              compass/money.py      -> kind_of, SPENDING_KINDS, spending_cents (ticket 1)
#              compass/periods.py    -> compare_totals, known_total, period_status (ticket 6)
#              compass/overview.py   -> month_period (ticket 5)
#              compass/evidence.py   -> coverage_for (ticket 3)
#   Used by:   tests/python/test_wrapped.py + fixtures/wrapped_golden.json (this ticket),
#              scripts/dump_wrapped_artifact.py (PR evidence). Later: the Wrapped cards
#              (Dev 4), ticket 15 (X-Ray on every card), ticket 16 (trend charts use chart_scale).
#
# THE SIX METRICS (Week 2 guide, ticket 13)
#   mom_change        spending delta and percent between two months, warnings travel with it
#   category_shares   category net / sum of POSITIVE category nets; net-refund category -> None
#   longest_streak    longest run of consecutive calendar days with at least one expense
#   top_merchants     merchants ranked by net spend (expense + refund), name A-Z on ties
#   refund_summary    total refunded cents, refund count and the refund rows' ids
#   chart_scale       y-axis limits; always includes 0, goes below 0 only for a negative value
#
# WORKED EXAMPLE (synthetic_oct.json + synthetic_sep.json)
#   Sep spending 8550, Oct 3700  -> MoM -4850, "-56.7"
#   Oct shares                   -> Coffee "32.4" (1200), Shopping "67.6" (2500)
#   Oct streak                   -> 1 (expenses on Oct 3, 10, 15)
#   Oct top merchants            -> Amazon 2500 (T3, T4), Starbucks 1200 (T1, T2)
#   Oct refunds                  -> 1500, count 1 (T4)
#   chart_scale([8550, 3700, 600]) -> (0, 8550); chart_scale([-1500, 1200]) -> (-1500, 1200)
#
# RULES THAT MUST NOT CHANGE
#   * Money stays in integer cents; percents and shares are Decimal, returned as text ("32.4").
#     No floats (test_no_floats.py scans this file).
#   * Only expense and refund rows count as spending; transfer, income and unknown never do.
#   * Corrections arrive through ledger() (effective_type / effective_category). This module
#     never writes to the database.
#   * A missing month has no number (None + missing_period), never a fake "$0" or "-100%".
#   * Ranking, What If, Guess the Damage and Awards stay in tickets 9-12's modules; this file
#     only adds the six metrics above.

from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Sequence

from compass.analytics import LedgerRow, ledger
from compass.evidence import coverage_for
from compass.money import SPENDING_KINDS, kind_of, spending_cents
from compass.overview import month_period
from compass.periods import compare_totals, known_total, period_status
from compass.tool_contracts import DateRange

SHARE_PLACES = Decimal("0.1")   # shares shown to one decimal place ("32.4")
TOP_MERCHANTS_N = 3             # how many merchants the Wrapped ranking card lists
RULES_VERSION = "wrapped-v1"    # bump when a metric rule changes


def _ordered(rows: Sequence[LedgerRow]) -> list[LedgerRow]:
    """Rows in ledger order (posted_date, id), so evidence ids never depend on input order."""
    return sorted(rows, key=lambda r: (r.posted_date, r.id))


def _spending_rows(rows: Sequence[LedgerRow]) -> list[LedgerRow]:
    return [r for r in _ordered(rows) if kind_of(r) in SPENDING_KINDS]


# ---------------------------------------------------------------------------
# 1. Month-over-month change
# ---------------------------------------------------------------------------

def spending_total(rows: Sequence[LedgerRow]) -> int:
    """Spending as positive cents (expenses minus refunds): October -> 3700, September -> 8550.

    A net-refund month is negative: October with T3 re-typed to transfer -> 1200 - 1500 = -300.
    """
    return spending_cents(rows)


def mom_change(prev_rows: Sequence[LedgerRow], curr_rows: Sequence[LedgerRow],
               prev_status: str, curr_status: str) -> dict:
    """Spending change from the previous month to the current one.

        Sep (8550, full) -> Oct (3700, full)    -> delta -4850, pct "-56.7", warnings []
        Oct (3700, full) -> Nov (600, partial)  -> delta -3100, pct "-83.8", ["partial_period"]
        missing -> Oct                          -> delta None, pct None, ["missing_period"]
    Built on periods.compare_totals, so there is exactly one percent formula in the repo.
    """
    prev_cents = known_total(prev_status, spending_total(prev_rows))
    curr_cents = known_total(curr_status, spending_total(curr_rows))
    delta, pct, warnings = compare_totals(prev_cents, curr_cents, prev_status, curr_status)
    return {"prev_cents": prev_cents, "curr_cents": curr_cents, "delta_cents": delta,
            "pct": pct, "warnings": list(warnings)}


# ---------------------------------------------------------------------------
# 2. Category share
# ---------------------------------------------------------------------------

def category_nets(rows: Sequence[LedgerRow]) -> dict[str, int]:
    """Net spending per effective category (positive = spent): October -> {Coffee 1200, Shopping 2500}."""
    net: dict[str, int] = defaultdict(int)
    for r in _spending_rows(rows):
        net[r.category] -= r.amount_cents
    return dict(sorted(net.items()))


def category_shares(rows: Sequence[LedgerRow]) -> dict[str, str | None]:
    """Each category's share of spending, as text with one decimal place.

    Denominator = the sum of POSITIVE category nets only. A category that is a net refund (or
    nets to zero) gets None and is shown as "net refund $X" instead, so no share can exceed 100%.
        October                -> {"Coffee": "32.4", "Shopping": "67.6"}
        October, T3 -> Gifts   -> {"Coffee": "23.1", "Gifts": "76.9", "Shopping": None}
    Each share is rounded on its own (ROUND_HALF_UP), so rounded shares can add up to 99.9 or
    100.1 (three equal categories -> 33.3 each). The unrounded shares always add up to 100.
    """
    nets = category_nets(rows)
    positive_total = sum(v for v in nets.values() if v > 0)
    out: dict[str, str | None] = {}
    for category, cents in nets.items():
        if cents > 0:
            share = (Decimal(cents) * 100 / positive_total).quantize(SHARE_PLACES, ROUND_HALF_UP)
            out[category] = str(share)
        else:
            out[category] = None
    return out


# ---------------------------------------------------------------------------
# 3. Spending streak
# ---------------------------------------------------------------------------

def longest_streak(rows: Sequence[LedgerRow]) -> int:
    """Longest run of consecutive calendar days with at least one EXPENSE.

        October (Oct 3, 10, 15)       -> 1
        Nov 1, 2, 3 and 5             -> 3
        no expenses                   -> 0
    Refunds, transfers and income never start or extend a streak; two expenses on one day
    count as one day.
    """
    days = sorted({date.fromisoformat(r.posted_date) for r in rows if kind_of(r) == "expense"})
    best = run = 0
    prev: date | None = None
    for d in days:
        run = run + 1 if prev is not None and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return best


# ---------------------------------------------------------------------------
# 4. Merchant ranking
# ---------------------------------------------------------------------------

def top_merchants(rows: Sequence[LedgerRow], n: int = TOP_MERCHANTS_N) -> list[dict]:
    """Merchants ranked by net spend (expenses minus refunds), highest first, name A-Z on ties.

        October -> [{"merchant": "Amazon",    "net_cents": 2500, "evidence_ids": ["T3", "T4"]},
                    {"merchant": "Starbucks", "net_cents": 1200, "evidence_ids": ["T1", "T2"]}]
    A merchant whose net is zero or a refund isn't ranked (it isn't "top spending").
    """
    if n < 1:
        raise ValueError("n must be at least 1")
    net: dict[str, int] = defaultdict(int)
    ids: dict[str, list[str]] = defaultdict(list)
    for r in _spending_rows(rows):
        net[r.merchant] -= r.amount_cents
        ids[r.merchant].append(r.id)
    ranked = sorted((m for m in net if net[m] > 0), key=lambda m: (-net[m], m))
    return [{"merchant": m, "net_cents": net[m], "evidence_ids": ids[m]} for m in ranked[:n]]


# ---------------------------------------------------------------------------
# 5. Refunds
# ---------------------------------------------------------------------------

def refund_summary(rows: Sequence[LedgerRow]) -> dict:
    """Total refunded (positive cents), number of refunds and their ids.

        October -> {"total_cents": 1500, "count": 1, "evidence_ids": ["T4"]}
        no refunds -> {"total_cents": 0, "count": 0, "evidence_ids": []}
    """
    refunds = [r for r in _ordered(rows) if kind_of(r) == "refund"]
    return {"total_cents": sum(r.amount_cents for r in refunds), "count": len(refunds),
            "evidence_ids": [r.id for r in refunds]}


# ---------------------------------------------------------------------------
# 6. Chart scale
# ---------------------------------------------------------------------------

def chart_scale(values: Sequence[int]) -> tuple[int, int]:
    """(low, high) for a chart's y-axis. Always includes 0; goes below 0 only for a negative value.

        chart_scale([8550, 3700, 600]) -> (0, 8550)
        chart_scale([-1500, 1200])     -> (-1500, 1200)
        chart_scale([-300])            -> (-300, 0)
        chart_scale([])                -> (0, 0)     the guide's min(0, *values) would raise here
    """
    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError(f"chart values must be integer cents, got {v!r}")
    return min([0, *values]), max([0, *values])


# ---------------------------------------------------------------------------
# 7. Database wrappers (ledger + coverage); the metrics above stay pure
# ---------------------------------------------------------------------------

def month_rows(con: sqlite3.Connection, month: str) -> tuple[list[LedgerRow], str]:
    """('2026-10') -> (October's ledger rows, "full"). Status from import coverage (ticket 6)."""
    start, end = month_period(month)
    rows = ledger(con, start, end)
    cov = coverage_for(con, DateRange(start=start, end=end))
    return rows, period_status(cov.covered_start, cov.complete, bool(rows))


def mom_for_months(con: sqlite3.Connection, prev_month: str, curr_month: str) -> dict:
    """mom_change for two months of the database: ('2026-09', '2026-10') -> delta -4850, "-56.7"."""
    prev_rows, prev_status = month_rows(con, prev_month)
    curr_rows, curr_status = month_rows(con, curr_month)
    return mom_change(prev_rows, curr_rows, prev_status, curr_status)


def wrapped_metrics(con: sqlite3.Connection, month: str, prev_month: str | None = None) -> dict:
    """Every metric for one month in one JSON-safe dict (for the artifact and the Wrapped UI).

    The status is always included, so a partial or missing month can't be shown as complete.
    """
    rows, status = month_rows(con, month)
    out = {
        "month": month,
        "status": status,
        "rules_version": RULES_VERSION,
        "spending_cents": known_total(status, spending_total(rows)),
        "category_nets": category_nets(rows),
        "category_shares": category_shares(rows),
        "longest_streak": longest_streak(rows),
        "top_merchants": top_merchants(rows),
        "refunds": refund_summary(rows),
    }
    if prev_month is not None:
        out["mom"] = mom_for_months(con, prev_month, month)
    return out
