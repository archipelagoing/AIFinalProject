"""Spending trends: monthly series, month-over-month slope, cumulative line and their charts.

Ticket CMP-1121-D2-02 (ticket 16, Gate 4): Spending insights and trend charts.
Acceptance: "Comparisons handle missing baseline."

HOW THIS FILE RELATES TO THE REPO
  Goes to:   git_repo/compass/trends.py (NEW file)
  Reads:     compass/evidence.py  -> _period_value (ticket 6): one month's spending + status
             compass/periods.py   -> trend_months, month_bounds, month_key, status_warnings,
                                     compare_totals (ticket 6)
             compass/wrapped.py   -> month_rows (ledger + status), chart_scale (ticket 13)
             compass/money.py     -> kind_of, SPENDING_KINDS, format_cents (ticket 1)
             compass/claims.py    -> verify (ticket 14): every sentence is checked against the
                                     computed series before it is shown
  Used by:   app.py -> show_trends; scripts/dump_trends_artifact.py

RULES (Week 2 guide, ticket 16, pages 33-37)
  1. A month is full, partial, unknown or missing (ticket 6). Missing -> total None, NEVER 0.
     "unknown" (rows but no recorded import coverage) is the repo's 4th state, not in the guide:
     its recorded total is shown, marked like a partial month, and kept out of the slope.
  2. MoM slope uses FULL months only, needs at least two, and is
     (last full total - first full total) / calendar months between them, in whole cents,
     rounded half-up. The guide divides by (number of full months - 1); that over-states the
     slope when a missing month sits between two full ones, so the months-elapsed divisor is
     used (same answer when the full months are consecutive: Sep -> Oct = 1).
  3. Cumulative spend = running total of expenses and refunds by day; a refund makes it go
     DOWN. The last point must equal the month's total from rule 1, or the chart is hidden.
  4. Charts plot integer cents and format the axis labels in Vega ("$" + value / 100, "-$" below zero), so no
     float appears in Python. The y-axis always contains 0 (wrapped.chart_scale); a missing
     month is a gap (invalid=None), never a $0 point; the segment into a partial / unknown
     month is a separate dashed layer.
  5. Sentences come from computed values only, through money.format_cents, and each one must
     pass claims.verify against the trend payload, or it is dropped.

Worked example (synthetic_oct.json + synthetic_sep.json, end month 2026-11, 4 months):
  2026-08 None missing | 2026-09 8550 full | 2026-10 3700 full | 2026-11 600 partial (to Nov 4)
  slope (3700 - 8550) / 1 = -4850 -> "Your spending fell by $48.50 a month (September to October)."
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Sequence

from compass import claims
from compass.evidence import _period_value
from compass.money import SPENDING_KINDS, format_cents, kind_of
from compass.periods import (compare_totals, month_bounds, month_key, status_warnings,
                             trend_months)
from compass.tool_contracts import DateRange
from compass.wrapped import chart_scale, month_rows
from compass.xray import REASON_TEXT

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DEFAULT_MONTHS = 4
MARKED_STATUSES = ("partial", "unknown")   # drawn dashed, shown, left out of the slope
DOLLAR_LABEL = "(datum.value < 0 ? '-$' : '$') + format(abs(datum.value) / 100, ',.2f')"
# Vega expression: the cents -> dollars division happens in the browser, not in Python.
DASH = [4, 4]


# ---------------------------------------------------------------------------
# 0. Small date helpers
# ---------------------------------------------------------------------------

def parse_month(value: date | str) -> date:
    """date(2026, 11, 1) | "2026-11" | "2026-11-01" -> date(2026, 11, 1).

    A date that is not the first of a month raises ValueError (same rule as category_trend).
    """
    if isinstance(value, date):
        d = value
    elif isinstance(value, str) and len(value) == 7:
        d = date.fromisoformat(value + "-01")
    elif isinstance(value, str):
        d = date.fromisoformat(value)
    else:
        raise ValueError(f"month must be a date or 'YYYY-MM' text, got {value!r}")
    if d.day != 1:
        raise ValueError(f"month must be the first day of a month: {d.isoformat()}")
    return d


def month_name(key: str, with_year: bool = False) -> str:
    """'2026-09' -> 'September' (or 'September 2026')."""
    d = parse_month(key)
    return f"{MONTH_NAMES[d.month - 1]} {d.year}" if with_year else MONTH_NAMES[d.month - 1]


def short_date(iso: str) -> str:
    """'2026-11-04' -> 'Nov 4'."""
    d = date.fromisoformat(iso)
    return f"{SHORT_MONTHS[d.month - 1]} {d.day}"


def months_between(first: str, last: str) -> int:
    """Calendar months from first to last: ('2026-09', '2026-10') -> 1."""
    a, b = parse_month(first), parse_month(last)
    return (b.year - a.year) * 12 + (b.month - a.month)


# ---------------------------------------------------------------------------
# 1. Monthly series
# ---------------------------------------------------------------------------

def _coverage_window(coverage, start: date, end: date) -> tuple[str | None, str | None]:
    """(covered_from, covered_through) inside [start, end), as ISO dates; inclusive end."""
    if coverage is None or coverage.covered_start is None or coverage.covered_end is None:
        return None, None
    lo = max(coverage.covered_start, start)
    hi = min(coverage.covered_end, end) - timedelta(days=1)
    if hi < lo:
        return None, None
    return lo.isoformat(), hi.isoformat()


def monthly_series(con: sqlite3.Connection, end_month: date | str,
                   months: int = DEFAULT_MONTHS) -> list[dict]:
    """One point per calendar month, OLDEST first, ending at end_month.

        monthly_series(con, "2026-11", 4) ->
          [{"month": "2026-08", "total_cents": None, "coverage": "missing", ...},
           {"month": "2026-09", "total_cents": 8550, "coverage": "full", ...},
           {"month": "2026-10", "total_cents": 3700, "coverage": "full", ...},
           {"month": "2026-11", "total_cents": 600, "coverage": "partial",
            "covered_through": "2026-11-04", ...}]
    Each total is ticket 6's _period_value(scope "all"), so a point always equals
    compare_periods for the same month. Missing months are None, never 0.
    """
    points = []
    for m in trend_months(parse_month(end_month), months):
        start, end = month_bounds(m)
        value = _period_value(con, "all", None, DateRange(start=start, end=end))
        covered_from, covered_through = _coverage_window(value.coverage, start, end)
        points.append({
            "month": month_key(m),
            "label": month_name(month_key(m), with_year=True),
            "total_cents": value.total_cents,
            "coverage": value.status,
            "covered_from": covered_from,
            "covered_through": covered_through,
            "source_result_id": value.source_result_id,
            "evidence_ids": list(value.evidence_ids),
            "excluded": [{"id": e.transaction_id, "reason": e.reason} for e in value.excluded],
        })
    return points


# ---------------------------------------------------------------------------
# 2. Slope and month-over-month changes
# ---------------------------------------------------------------------------

def mom_slope(series: Sequence[dict]) -> dict:
    """Average change per month across FULL months only.

        Sep 8550 full, Oct 3700 full, Nov 600 partial
            -> {"slope_cents": -4850, "first": "2026-09", "last": "2026-10", ...}
        one full month (or none) -> slope_cents None: "no baseline", never 0
        Sep 8550 full, Oct missing, Nov 3700 full -> (3700 - 8550) / 2 = -2425
    Rounded half-up (away from zero on a .5): -4851 over 2 months -> -2426.
    """
    full = [p for p in series if p["coverage"] == "full" and p["total_cents"] is not None]
    left_out = [{"month": p["month"], "why": p["coverage"]}
                for p in series if p["coverage"] != "full"]
    if len(full) < 2:
        return {"slope_cents": None, "first": None, "last": None,
                "months_used": [p["month"] for p in full], "left_out": left_out}
    first, last = full[0], full[-1]
    change = Decimal(last["total_cents"] - first["total_cents"])
    slope = int((change / months_between(first["month"], last["month"]))
                .quantize(Decimal(1), ROUND_HALF_UP))
    return {"slope_cents": slope, "first": first["month"], "last": last["month"],
            "months_used": [p["month"] for p in full], "left_out": left_out}


def month_changes(series: Sequence[dict]) -> list[dict]:
    """Change from the previous month for every point (ticket 6 compare_totals rules).

        Sep (Aug missing)        -> delta None, pct None, note "no baseline (August missing)"
        Oct (Sep 8550 -> 3700)   -> delta -4850, pct "-56.7"
        Nov (Oct 3700 -> 600 p.) -> delta -3100, pct "-83.8", warnings ("partial_period",)
        previous month 0 cents   -> delta shown, pct None, "no_baseline"
    """
    out = []
    for i, p in enumerate(series):
        row = {"month": p["month"], "delta_cents": None, "pct": None, "warnings": [], "note": None}
        if i == 0:
            row["note"] = "no baseline (no earlier month in the chart)"
            out.append(row)
            continue
        prev = series[i - 1]
        delta, pct, warnings = compare_totals(prev["total_cents"], p["total_cents"],
                                              prev["coverage"], p["coverage"])
        row.update(delta_cents=delta, pct=pct, warnings=list(warnings))
        if prev["total_cents"] is None:
            row["note"] = f"no baseline ({month_name(prev['month'])} missing)"
        elif p["total_cents"] is None:
            row["note"] = f"no data for {month_name(p['month'])}"
        elif pct is None:
            row["note"] = f"no baseline ({month_name(prev['month'])} was $0.00)"
        out.append(row)
    return out


# ---------------------------------------------------------------------------
# 3. Cumulative spend within one month
# ---------------------------------------------------------------------------

def cumulative(rows) -> list[dict]:
    """Running spending total by day; one point per day that had spending.

        October: Oct 3 575 | Oct 10 1200 | Oct 15 5200 | Oct 20 3700 (refund: goes down)
        Oct 25 transfer and Oct 31 paycheck are not spending -> no point, line stays at 3700.
    rows need .id, .posted_date, .kind, .amount_cents (LedgerRow / Txn).
    """
    out: list[dict] = []
    running = 0
    for r in sorted(rows, key=lambda r: (r.posted_date, r.id)):
        if kind_of(r) not in SPENDING_KINDS:
            continue
        running -= r.amount_cents
        if out and out[-1]["date"] == r.posted_date:
            out[-1]["cents"] = running
            out[-1]["evidence_ids"].append(r.id)
        else:
            out.append({"date": r.posted_date, "cents": running, "evidence_ids": [r.id]})
    return out


def month_cumulative(con: sqlite3.Connection, month: date | str) -> dict:
    """Cumulative line for one month, reconciled against the monthly total.

        state "ready"    points + total_cents; last point == the month's spending total
        state "missing"  no data for the month -> no chart (never a flat $0 line)
        state "empty"    data, but no spending rows -> no chart, "No spending recorded"
        state "hidden"   last point != monthly total -> fail closed, chart not shown
    """
    m = parse_month(month)
    key = month_key(m)
    point = monthly_series(con, m, 2)[-1]
    base = {"month": key, "coverage": point["coverage"], "covered_through": point["covered_through"],
            "total_cents": point["total_cents"], "points": [], "excluded": point["excluded"]}
    if point["coverage"] == "missing":
        return {**base, "state": "missing"}
    rows, _ = month_rows(con, key)
    points = cumulative(rows)
    if not points:
        return {**base, "state": "empty"}
    if points[-1]["cents"] != point["total_cents"]:
        return {**base, "state": "hidden", "points": [],
                "recomputed_cents": points[-1]["cents"]}
    return {**base, "state": "ready", "points": points}


# ---------------------------------------------------------------------------
# 4. Sentences under the charts
# ---------------------------------------------------------------------------

def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def trend_sentences(series: Sequence[dict], slope: dict) -> list[str]:
    """Plain sentences built from the computed values only, in a fixed order:
    trend, then partial / unknown months, then missing months.

        guide fixture -> ["Your spending fell by $48.50 a month (September to October).",
                          "November only has data through Nov 4, so it's shown dashed and
                           left out of the trend.",
                          "No data for August."]
    """
    out = []
    s = slope["slope_cents"]
    if s is None:
        out.append("Not enough full months to show a trend yet.")
    else:
        years_differ = slope["first"][:4] != slope["last"][:4]
        span = (f"{month_name(slope['first'], years_differ)} to "
                f"{month_name(slope['last'], years_differ)}")
        if s < 0:
            out.append(f"Your spending fell by {format_cents(-s)} a month ({span}).")
        elif s > 0:
            out.append(f"Your spending rose by {format_cents(s)} a month ({span}).")
        else:
            out.append(f"Your spending stayed the same ({span}).")
    for p in series:
        if p["coverage"] == "partial":
            if p["covered_through"] and p["covered_from"] == p["month"] + "-01":
                have = f"only has data through {short_date(p['covered_through'])}"
            else:
                have = "only has part of the month's data"
            out.append(f"{month_name(p['month'])} {have}, so it's shown dashed "
                       "and left out of the trend.")
        elif p["coverage"] == "unknown":
            out.append(f"{month_name(p['month'])}'s coverage isn't recorded, so it's shown "
                       "dashed and left out of the trend.")
    missing = [month_name(p["month"]) for p in series if p["coverage"] == "missing"]
    if missing:
        out.append(f"No data for {_join(missing)}.")
    return out


def cumulative_sentences(result: dict) -> list[str]:
    """Caption for the cumulative chart, from its points only.

        October -> ["October spending came to $37.00.",
                    "It dropped by $15.00 on Oct 20 because of refunds."]
    """
    name = month_name(result["month"])
    if result["state"] == "missing":
        return [f"No data for {name}."]
    if result["state"] == "empty":
        return [f"No spending recorded in {name}."]
    if result["state"] == "hidden":
        return [f"{name}'s running total doesn't add up, so this chart is hidden."]
    points = result["points"]
    if result["coverage"] == "partial" and result["covered_through"]:
        out = [f"{name} spending was {format_cents(points[-1]['cents'])} through "
               f"{short_date(result['covered_through'])}."]
    else:
        out = [f"{name} spending came to {format_cents(points[-1]['cents'])}."]
    prev = 0
    for p in points:
        if p["cents"] < prev:
            out.append(f"It dropped by {format_cents(prev - p['cents'])} on "
                       f"{short_date(p['date'])} because of refunds.")
        prev = p["cents"]
    return out


def verified(sentences: Sequence[str], payload: dict) -> list[str]:
    """Keep only sentences whose every number is supported by payload (ticket 14 verifier)."""
    return [s for s in sentences if claims.verify(s, [payload]).ok]


# ---------------------------------------------------------------------------
# 5. One call for the app and the artifact
# ---------------------------------------------------------------------------

def _claim_values(series, changes, slope, cum) -> dict:
    """The traced numbers a sentence may state (abs cents; claims ignores the sign)."""
    drops = []
    prev = 0
    for p in cum.get("points", []):
        if p["cents"] < prev:
            drops.append(prev - p["cents"])
        prev = p["cents"]
    return {
        "evidence_ids": sorted({i for p in series for i in p["evidence_ids"]}),
        "slope_cents": slope["slope_cents"],
        "months": [{"total_cents": p["total_cents"]} for p in series],
        "changes": [{"delta_cents": c["delta_cents"], "pct": c["pct"]} for c in changes],
        "cumulative_end_cents": cum["points"][-1]["cents"] if cum.get("points") else None,
        "drops": [{"drop_cents": d} for d in drops],
    }


def build_trends(con: sqlite3.Connection, end_month: date | str,
                 months: int = DEFAULT_MONTHS) -> dict:
    """Series, changes, slope, cumulative line and verified sentences for one end month."""
    series = monthly_series(con, end_month, months)
    changes = month_changes(series)
    slope = mom_slope(series)
    cum = month_cumulative(con, end_month)
    payload = _claim_values(series, changes, slope, cum)
    trend_text = trend_sentences(series, slope)
    cum_text = cumulative_sentences(cum)
    kept_trend, kept_cum = verified(trend_text, payload), verified(cum_text, payload)
    return {
        "end_month": month_key(parse_month(end_month)),
        "series": series,
        "changes": changes,
        "slope": slope,
        "warnings": list(status_warnings([p["coverage"] for p in series])),
        "cumulative": cum,
        "sentences": kept_trend,
        "cumulative_sentences": kept_cum,
        "dropped_sentences": [s for s in trend_text + cum_text
                              if s not in kept_trend and s not in kept_cum],
    }


# ---------------------------------------------------------------------------
# 6. Charts (Altair; integer cents in, dollar labels out)
# ---------------------------------------------------------------------------

def trend_rows(series: Sequence[dict]) -> tuple[list[dict], list[dict]]:
    """(points, dashed segments) for trend_chart.

    points: every month; "solid_cents" is the total for FULL months only, None otherwise, so
            the solid line breaks around partial / unknown / missing months.
    dashed: for each partial / unknown month with a total, a two-point segment from the
            previous month (if it has a total) to it, grouped by "segment".
    """
    points, dashed = [], []
    for i, p in enumerate(series):
        cents = p["total_cents"]
        points.append({
            "month": p["month"], "total_cents": cents, "coverage": p["coverage"],
            "solid_cents": cents if p["coverage"] == "full" else None,
            "total_text": "no data" if cents is None else format_cents(cents),
        })
        if p["coverage"] in MARKED_STATUSES and cents is not None:
            seg = p["month"]
            prev = series[i - 1] if i else None
            if prev is not None and prev["total_cents"] is not None:
                dashed.append({"month": prev["month"], "total_cents": prev["total_cents"],
                               "segment": seg})
            dashed.append({"month": p["month"], "total_cents": cents, "segment": seg})
    return points, dashed


def trend_chart(series: Sequence[dict]):
    """Monthly spending line: zero-based y-axis, gaps for missing months, dashed partial."""
    import altair as alt

    points, dashed = trend_rows(series)
    values = [p["total_cents"] for p in series if p["total_cents"] is not None]
    low, high = chart_scale(values)
    months = [p["month"] for p in series]
    x = alt.X("month:O", title="Month", sort=months)
    y_scale = alt.Scale(zero=True, domain=[low, high])
    y_axis = alt.Axis(labelExpr=DOLLAR_LABEL)
    # invalid=None would keep empty values and draw them at $0. This setting breaks the line there.
    solid = (alt.Chart(alt.Data(values=points))
             .mark_line(invalid="break-paths-show-path-domains")
             .encode(x=x, y=alt.Y("solid_cents:Q", title="Spending", scale=y_scale, axis=y_axis)))
    layers = [solid]
    if dashed:
        layers.append(alt.Chart(alt.Data(values=dashed))
                      .mark_line(strokeDash=DASH)
                      .encode(x=x, y=alt.Y("total_cents:Q", scale=y_scale, axis=y_axis),
                              detail="segment:N"))
    marks = (alt.Chart(alt.Data(values=points))
             .mark_point(filled=True, size=60, invalid="filter")
             .encode(x=x, y=alt.Y("total_cents:Q", scale=y_scale, axis=y_axis),
                     shape=alt.Shape("coverage:N", title="Coverage"),
                     tooltip=[alt.Tooltip("month:O", title="Month"),
                              alt.Tooltip("total_text:N", title="Spending"),
                              alt.Tooltip("coverage:N", title="Coverage")]))
    layers.append(marks)
    return alt.layer(*layers).properties(title="How did monthly spending change?")


def cumulative_chart(result: dict):
    """Running spending total for one month, stepping on each spending day."""
    import altair as alt

    rows = [{"date": p["date"], "cents": p["cents"], "total_text": format_cents(p["cents"])}
            for p in result["points"]]
    low, high = chart_scale([p["cents"] for p in result["points"]])
    return (alt.Chart(alt.Data(values=rows))
            .mark_line(interpolate="step-after", point=True)
            .encode(x=alt.X("date:T", title="Day"),
                    y=alt.Y("cents:Q", title="Running spending",
                            scale=alt.Scale(zero=True, domain=[low, high]),
                            axis=alt.Axis(labelExpr=DOLLAR_LABEL)),
                    tooltip=[alt.Tooltip("date:T", title="Day"),
                             alt.Tooltip("total_text:N", title="Running total")])
            .properties(title=f"When did {month_name(result['month'])} spending build up?"))


# ---------------------------------------------------------------------------
# 7. Table equivalents (screen readers, README G10)
# ---------------------------------------------------------------------------

COVERAGE_TEXT = {"full": "full month", "partial": "partial month", "unknown": "coverage not recorded",
                 "missing": "no data"}


def trend_table(trends: dict) -> list[dict]:
    """One row per month: Month | Spending | Coverage | Change from previous month."""
    out = []
    for p, c in zip(trends["series"], trends["changes"]):
        if c["delta_cents"] is None:
            change = c["note"] or "--"
        else:
            change = format_cents(c["delta_cents"])
            if c["pct"] is not None:
                change += f" ({c['pct']}%)"
            if "partial_period" in c["warnings"] and p["coverage"] == "partial":
                change += ", partial month"
        cov = COVERAGE_TEXT[p["coverage"]]
        if p["coverage"] == "partial" and p["covered_through"]:
            cov += f" (through {short_date(p['covered_through'])})"
        out.append({"Month": p["label"],
                    "Spending": "no data" if p["total_cents"] is None else format_cents(p["total_cents"]),
                    "Coverage": cov, "Change from previous month": change})
    return out


def excluded_line(result: dict) -> str:
    """'Not counted: T5 (transfer between your accounts), T6 (income, not spending)' or 'None'.

    Words come from ticket 7's xray.REASON_TEXT (one dict for every X-Ray), never raw codes.
    """
    parts = [f"{e['id']} ({REASON_TEXT.get(e['reason'], 'not counted')})"
             for e in result.get("excluded", [])]
    return "Not counted: " + (", ".join(parts) if parts else "None")


def cumulative_table(result: dict) -> list[dict]:
    """One row per spending day: Day | Running total."""
    return [{"Day": short_date(p["date"]), "Running total": format_cents(p["cents"]),
             "Transactions": ", ".join(p["evidence_ids"])} for p in result["points"]]
