# compass/periods.py
#
# Ticket CMP-1114-D2-01 (Gate 2): period comparison tools - the pure rules.
# Scope from the ticket: "Add compare_periods and category trend tools with missing-period warnings."
# Acceptance: "Correct month delta and zero-denominator behavior."
#
# WHAT THIS FILE IS
#   The small, deterministic rules behind compare_periods and category_trend:
#       - calendar months as half-open periods [first day, first day of next month)
#       - the status of a period: full | partial | unknown | missing
#       - delta and percent change between two periods, with warnings
#   A naive "did I spend more than last month?" goes wrong in three ways, and each one
#   has a rule here:
#       1. a full month compared with a partial one   -> warning partial_period
#       2. a month with no data treated as $0          -> total None + warning missing_period
#       3. dividing by zero when the baseline is $0    -> pct_change None + warning no_baseline
#
# WHAT THIS FILE IS NOT
#   - No SQL and no Pydantic. compass/evidence.py reads rows, runs the ticket 4 summaries for
#     each period, and builds the tool results; it calls these functions for the rules.
#   - No money rules of its own. The percentage is money.pct_change (ticket 1), which divides
#     by abs(baseline) and rounds ROUND_HALF_UP to 0.1. Totals come from compass/spending.py.
#   Keeping it pure (values in, values out) means every rule is tested without a database.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/periods.py (NEW file)
#   Uses:      compass/money.py   -> pct_change (ticket 1)
#   Used by:   compass/evidence.py -> _period_value, _compare_periods, _category_trend
#              tests/python/test_periods.py -> pure rule tests, no database
#   Sits next to: compass/overview.py's month_period("2026-10"), which does the same month
#              arithmetic for text months. This file works on date objects (what the tools
#              receive) and is not imported by overview.py, so ticket 5 is unchanged.
#
# STATUS OF A PERIOD (decided from ticket 2's import_coverage, via evidence.coverage_for)
#   full     an import covers the whole period                      October in the fixture
#   partial  imports cover only part of it                          November (data to Nov 4)
#   unknown  no import coverage is recorded, but transactions exist (CSVs from the repo's
#            importer, which does not fill import_coverage yet - same idea as ticket 5's
#            "coverage unverified"). The recorded total is shown, with a warning.
#   missing  no import covers it and no transactions are in it      September in the fixture
#            -> total is None ("we don't know"), never 0 ("we know you spent nothing")
#
# THE SHARED FIXTURE (import covers 2026-10-01 .. 2026-11-05, exclusive)
#   T1 Oct 03 Starbucks  Coffee     -575    expense
#   T2 Oct 10 Starbucks  Coffee     -625    expense
#   T3 Oct 15 Amazon     Shopping  -4000    expense
#   T4 Oct 20 Amazon     Shopping  +1500    refund
#   T5 Oct 25 Transfer   Transfer -20000    transfer
#   T6 Oct 31 Paycheck   Income  +200000    income
#   T7 Nov 04 Starbucks  Coffee     -600    expense

from __future__ import annotations
# Type hints are kept as text, so "int | None" works on every Python version the repo supports.

from datetime import date
# Calendar dates. Month ends are always computed as date(y, m, 1) of the NEXT month,
# never "+30 days" - February and 31-day months break that.

from typing import Literal, Sequence
# Literal  = "only these exact strings" (statuses and warnings).
# Sequence = list-like: can be looped over many times and indexed.

from compass.money import pct_change
# pct_change(1200, 600) -> Decimal('-50.0'); pct_change(0, 3000) -> None;
# pct_change(-300, 600) -> Decimal('300.0') (divides by abs(old), so a rise stays a rise).

PeriodStatus = Literal["full", "partial", "unknown", "missing"]
# How much we know about a period (see STATUS OF A PERIOD above).

PeriodWarning = Literal["missing_period", "partial_period", "unverified_period", "no_baseline"]
# Warnings a comparison or trend can carry. They are PART OF THE RESULT (not a log line), so
# every UI and model answer that uses the numbers also receives the caveat.
#   missing_period    a period has no data at all -> its total, delta and pct are None
#   partial_period    a period is only partly covered -> numbers are shown but may grow
#   unverified_period a period has transactions but no recorded coverage -> numbers shown
#   no_baseline       the earlier total is 0 -> pct_change is None (no division by zero)

WARNING_ORDER: tuple[str, ...] = ("missing_period", "partial_period", "unverified_period", "no_baseline")
# Warnings are always listed in this fixed order, so the same data gives byte-identical
# results (and the same result_id) every time, whatever order the periods were checked in.

STATUS_WARNING = {"missing": "missing_period", "partial": "partial_period", "unknown": "unverified_period"}
# Which warning each status raises. "full" raises none.

MIN_TREND_MONTHS = 2
MAX_TREND_MONTHS = 24
# category_trend shows 2-24 calendar months. One month is not a trend; 24 keeps one call small
# and is the furthest back a two-year statement history goes.


# ---------------------------------------------------------------------------
# 1. Calendar months
# ---------------------------------------------------------------------------

def is_month_start(d: date) -> bool:
    """True if d is the first day of a month.

        is_month_start(date(2026, 11, 1)) -> True
        is_month_start(date(2026, 11, 4)) -> False
    """
    return d.day == 1


def next_month(d: date) -> date:
    """First day of the month after d's month.

        next_month(date(2026, 10, 1))  -> date(2026, 11, 1)
        next_month(date(2026, 10, 31)) -> date(2026, 11, 1)
        next_month(date(2026, 12, 15)) -> date(2027, 1, 1)    (year rolls over)
        next_month(date(2028, 2, 1))   -> date(2028, 3, 1)    (leap February: no "+30 days")
    """
    return date(d.year + 1, 1, 1) if d.month == 12 else date(d.year, d.month + 1, 1)


def previous_month(d: date) -> date:
    """First day of the month before d's month.

        previous_month(date(2026, 11, 1)) -> date(2026, 10, 1)
        previous_month(date(2027, 1, 1))  -> date(2026, 12, 1)
    """
    return date(d.year - 1, 12, 1) if d.month == 1 else date(d.year, d.month - 1, 1)


def month_bounds(month_start: date) -> tuple[date, date]:
    """(start, end) of one calendar month as a half-open period: end is NOT included.

        month_bounds(date(2026, 10, 1)) -> (date(2026, 10, 1), date(2026, 11, 1))
        month_bounds(date(2026, 2, 1))  -> (date(2026, 2, 1), date(2026, 3, 1))     28 days
        month_bounds(date(2026, 10, 9)) -> ValueError (not the first day of a month)
    """
    if not is_month_start(month_start):
        raise ValueError(f"not the first day of a month: {month_start.isoformat()}")
    return month_start, next_month(month_start)


def month_key(month_start: date) -> str:
    """date(2026, 10, 1) -> '2026-10' (the label each trend point carries)."""
    return f"{month_start.year:04d}-{month_start.month:02d}"


def trend_months(end_month: date, months: int) -> list[date]:
    """The first day of each month in a trend, OLDEST first, ending at end_month.

        trend_months(date(2026, 11, 1), 3) -> [date(2026, 9, 1), date(2026, 10, 1), date(2026, 11, 1)]
        trend_months(date(2027, 1, 1), 2)  -> [date(2026, 12, 1), date(2027, 1, 1)]
    Raises ValueError for a mid-month end_month or a count outside 2..24 (the tool's schema
    already rejects both; this guard keeps the function safe on its own).
    """
    if not is_month_start(end_month):
        raise ValueError(f"end_month must be the first day of a month: {end_month.isoformat()}")
    if not MIN_TREND_MONTHS <= months <= MAX_TREND_MONTHS:
        raise ValueError(f"months must be {MIN_TREND_MONTHS}-{MAX_TREND_MONTHS}, got {months}")
    out = [end_month]
    while len(out) < months:
        out.append(previous_month(out[-1]))
    return out[::-1]
    # Built newest-first by stepping back one month at a time, then reversed: [::-1].


# ---------------------------------------------------------------------------
# 2. Status of a period
# ---------------------------------------------------------------------------

def period_status(covered_start: date | None, complete: bool, has_rows: bool) -> PeriodStatus:
    """Decide full | partial | unknown | missing from coverage and whether any rows exist.

    covered_start  evidence.coverage_for(...).covered_start: None = no import overlaps the period
    complete       evidence.coverage_for(...).complete: the imports reach both ends of the period
    has_rows       any transaction (of any type) is posted inside the period

        period_status(date(2026, 10, 1), True,  True)  -> "full"      October
        period_status(date(2026, 10, 1), False, True)  -> "partial"   November (to Nov 4)
        period_status(None,              False, True)  -> "unknown"   importer CSV, no coverage row
        period_status(None,              False, False) -> "missing"   September
    """
    if covered_start is None:
        return "unknown" if has_rows else "missing"
        # Rows with no coverage record: the rows are real, so their total is real - but we
        # can't say the period is complete. Neither rows nor coverage: we know nothing.
    return "full" if complete else "partial"


def known_total(status: PeriodStatus, total_cents: int) -> int | None:
    """The total a period may report: None for a missing period, else the recorded total.

        known_total("full", 1200)   -> 1200
        known_total("partial", 0)   -> 0       covered Nov 1-4 and nothing was spent: a known zero
        known_total("missing", 0)   -> None    nothing imported: unknown, NOT zero
    """
    return None if status == "missing" else total_cents


# ---------------------------------------------------------------------------
# 3. Warnings, delta and percent change
# ---------------------------------------------------------------------------

def ordered_warnings(found: Sequence[str]) -> tuple[str, ...]:
    """Unique warnings in WARNING_ORDER.

        ordered_warnings(["partial_period", "missing_period", "partial_period"])
            -> ("missing_period", "partial_period")
    Anything not in WARNING_ORDER raises ValueError, so a typo can't reach the UI.
    """
    unknown = set(found) - set(WARNING_ORDER)
    if unknown:
        raise ValueError(f"unknown warning(s): {sorted(unknown)}")
    return tuple(w for w in WARNING_ORDER if w in found)


def status_warnings(statuses: Sequence[PeriodStatus]) -> tuple[str, ...]:
    """The warnings a set of period statuses raises, in WARNING_ORDER.

        status_warnings(["missing", "full", "partial"]) -> ("missing_period", "partial_period")
        status_warnings(["full", "full"])               -> ()
    """
    return ordered_warnings([STATUS_WARNING[s] for s in statuses if s in STATUS_WARNING])


def compare_totals(a_cents: int | None, b_cents: int | None,
                   a_status: PeriodStatus, b_status: PeriodStatus
                   ) -> tuple[int | None, str | None, tuple[str, ...]]:
    """Delta, percent change and warnings for "period a -> period b", in spending terms.

    a_cents / b_cents  spending totals (positive = spent); None for a missing period
    Returns (delta_cents, pct_change, warnings):
        delta_cents  b - a, integer cents; positive = spent MORE in b. None if either is missing.
        pct_change   money.pct_change as TEXT ("-50.0"), so Decimal precision survives JSON.
                     None if either period is missing, or if a is 0 (no baseline).
        warnings     status warnings, plus no_baseline when a is 0

    The four golden cases (fixture + a Gym -3000 on Nov 2):
        compare_totals(1200, 600,  "full", "partial") -> (-600,  "-50.0",  ("partial_period",))
        compare_totals(2500, 0,    "full", "partial") -> (-2500, "-100.0", ("partial_period",))
        compare_totals(0,    3000, "full", "partial") -> (3000,  None, ("partial_period", "no_baseline"))
        compare_totals(None, 3700, "missing", "full") -> (None,  None, ("missing_period",))
    Negative baseline (a net-refund month): compare_totals(-300, 600, "full", "full")
        -> (900, "300.0", ())   divides by abs(-300), so going from a refund to spending is a rise.
    No code path divides by zero: a == 0 returns before money.pct_change is asked.
    """
    found = list(status_warnings([a_status, b_status]))
    if a_cents is None or b_cents is None:
        return None, None, ordered_warnings(found)
        # A missing period has no number, so there is nothing to subtract. Never treat it as 0:
        # that is exactly the fake "-100%" drop the ticket warns about.
    delta = b_cents - a_cents
    if a_cents == 0:
        found.append("no_baseline")
        return delta, None, ordered_warnings(found)
        # $0 -> $30 has a real delta (+$30) but no meaningful percentage.
    pct = pct_change(a_cents, b_cents)
    return delta, str(pct), ordered_warnings(found)
    # str(Decimal('-50.0')) -> '-50.0'. Never float(): that would bring back rounding noise.
