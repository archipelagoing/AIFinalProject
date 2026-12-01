# tests/python/test_periods.py
#
# Ticket CMP-1114-D2-01 (Gate 2): the pure period rules in compass/periods.py - no database.
# Acceptance covered here: "Correct month delta and zero-denominator behavior."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_periods.py (NEW file)
#   Tests:     compass/periods.py (month arithmetic, period status, delta / pct / warnings)
#   The same rules end-to-end on a real database: tests/python/test_compare_periods.py.
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_periods.py

from datetime import date
from decimal import Decimal

import pytest

from compass.money import pct_change
from compass.periods import (
    MAX_TREND_MONTHS,
    MIN_TREND_MONTHS,
    WARNING_ORDER,
    compare_totals,
    known_total,
    month_bounds,
    month_key,
    next_month,
    ordered_warnings,
    period_status,
    previous_month,
    status_warnings,
    trend_months,
)


# ---------------------------------------------------------------------------
# 1. Calendar months: never "+30 days"
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("given, want", [
    (date(2026, 10, 1), date(2026, 11, 1)),
    (date(2026, 10, 31), date(2026, 11, 1)),      # 31-day month: +30 days would land on Oct 31
    (date(2026, 1, 31), date(2026, 2, 1)),        # +30 days would skip to March 2
    (date(2026, 2, 1), date(2026, 3, 1)),         # 28-day February
    (date(2028, 2, 1), date(2028, 3, 1)),         # leap February (29 days)
    (date(2026, 12, 1), date(2027, 1, 1)),        # year rolls over
])
def test_next_month(given, want):
    assert next_month(given) == want


@pytest.mark.parametrize("given, want", [
    (date(2026, 11, 1), date(2026, 10, 1)),
    (date(2027, 1, 1), date(2026, 12, 1)),        # year rolls back
    (date(2026, 3, 15), date(2026, 2, 1)),
])
def test_previous_month(given, want):
    assert previous_month(given) == want


def test_month_bounds_are_half_open_and_reject_mid_month():
    assert month_bounds(date(2026, 10, 1)) == (date(2026, 10, 1), date(2026, 11, 1))
    start, end = month_bounds(date(2026, 2, 1))
    assert (end - start).days == 28
    start, end = month_bounds(date(2028, 2, 1))
    assert (end - start).days == 29
    with pytest.raises(ValueError):
        month_bounds(date(2026, 10, 9))


def test_month_key():
    assert month_key(date(2026, 10, 1)) == "2026-10"
    assert month_key(date(2027, 1, 1)) == "2027-01"


def test_trend_months_oldest_first_and_across_year_end():
    assert trend_months(date(2026, 11, 1), 3) == [date(2026, 9, 1), date(2026, 10, 1), date(2026, 11, 1)]
    assert trend_months(date(2027, 2, 1), 4) == [date(2026, 11, 1), date(2026, 12, 1),
                                                  date(2027, 1, 1), date(2027, 2, 1)]
    assert len(trend_months(date(2026, 11, 1), MAX_TREND_MONTHS)) == 24


@pytest.mark.parametrize("end_month, months", [
    (date(2026, 11, 4), 3),                       # not the first of a month
    (date(2026, 11, 1), MIN_TREND_MONTHS - 1),    # 1 month is not a trend
    (date(2026, 11, 1), MAX_TREND_MONTHS + 1),
])
def test_trend_months_guards(end_month, months):
    with pytest.raises(ValueError):
        trend_months(end_month, months)


# ---------------------------------------------------------------------------
# 2. Period status and "missing is not zero"
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("covered_start, complete, has_rows, want", [
    (date(2026, 10, 1), True, True, "full"),       # October
    (date(2026, 10, 1), True, False, "full"),      # covered, nothing happened: still full
    (date(2026, 10, 1), False, True, "partial"),   # November (to Nov 4)
    (date(2026, 10, 1), False, False, "partial"),
    (None, False, True, "unknown"),                # importer CSV: rows but no coverage record
    (None, False, False, "missing"),               # September
])
def test_period_status(covered_start, complete, has_rows, want):
    assert period_status(covered_start, complete, has_rows) == want


def test_known_total_never_turns_missing_into_zero():
    assert known_total("missing", 0) is None
    assert known_total("partial", 0) == 0         # a covered, quiet period is a real zero
    assert known_total("unknown", 500) == 500
    assert known_total("full", -1500) == -1500    # a net refund stays negative


# ---------------------------------------------------------------------------
# 3. Warnings
# ---------------------------------------------------------------------------

def test_warnings_are_unique_and_in_fixed_order():
    assert ordered_warnings(["no_baseline", "partial_period", "missing_period", "partial_period"]) == \
        ("missing_period", "partial_period", "no_baseline")
    assert ordered_warnings([]) == ()
    assert WARNING_ORDER == ("missing_period", "partial_period", "unverified_period", "no_baseline")


def test_unknown_warning_is_rejected():
    with pytest.raises(ValueError):
        ordered_warnings(["partial_periods"])     # typo can't reach the UI


def test_status_warnings():
    assert status_warnings(["full", "full"]) == ()
    assert status_warnings(["partial", "missing"]) == ("missing_period", "partial_period")
    assert status_warnings(["unknown", "full"]) == ("unverified_period",)


# ---------------------------------------------------------------------------
# 4. Delta, percent change, zero denominator
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("a, b, sa, sb, want", [
    # The guide's four golden cases
    (1200, 600, "full", "partial", (-600, "-50.0", ("partial_period",))),
    (2500, 0, "full", "partial", (-2500, "-100.0", ("partial_period",))),
    (0, 3000, "full", "partial", (3000, None, ("partial_period", "no_baseline"))),
    (None, 3700, "missing", "full", (None, None, ("missing_period",))),
    # More
    (3700, 600, "full", "partial", (-3100, "-83.8", ("partial_period",))),    # -83.78 half-up
    (600, 3700, "partial", "full", (3100, "516.7", ("partial_period",))),     # 516.66 half-up
    (1200, 1200, "full", "full", (0, "0.0", ())),                             # no change
    (1000, 1333, "full", "full", (333, "33.3", ())),
    (1000, 1335, "full", "full", (335, "33.5", ())),
    (2000, 2001, "full", "full", (1, "0.1", ())),                             # 0.05 -> 0.1 (half-up)
    (-300, 600, "full", "full", (900, "300.0", ())),                          # negative baseline
    (-1500, 600, "full", "partial", (2100, "140.0", ("partial_period",))),
    (2500, None, "full", "missing", (None, None, ("missing_period",))),       # missing LATER period
    (None, None, "missing", "missing", (None, None, ("missing_period",))),
    (0, 0, "full", "full", (0, None, ("no_baseline",))),                      # 0 -> 0: no division
    (1200, 600, "unknown", "unknown", (-600, "-50.0", ("unverified_period",))),
])
def test_compare_totals(a, b, sa, sb, want):
    assert compare_totals(a, b, sa, sb) == want


def test_pct_change_is_text_matching_money_pct_change():
    delta, pct, _ = compare_totals(1200, 600, "full", "full")
    assert isinstance(pct, str) and not isinstance(pct, float)
    assert Decimal(pct) == pct_change(1200, 600)
    # Same number money.py (ticket 1) computes - this file adds no rounding of its own.


def test_zero_baseline_never_divides():
    # If compare_totals asked money.pct_change for a 0 baseline it would get None anyway,
    # but the warning must still be added. No ZeroDivisionError, no inf, no NaN.
    for b in (0, 1, -1, 10**12):
        delta, pct, warnings = compare_totals(0, b, "full", "full")
        assert delta == b and pct is None and "no_baseline" in warnings


def test_delta_is_exact_for_large_amounts():
    # Integer cents: no float rounding even near the top of realistic ranges.
    a, b = 9_007_199_254_740_993, 9_007_199_254_740_995   # above 2**53, where floats lose cents
    delta, _, _ = compare_totals(a, b, "full", "full")
    assert delta == 2
