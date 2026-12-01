# compass/overview.py
#
# Ticket CMP-1112-D2-05 (Gate 1 exit): the data behind the Financial overview card.
# Acceptance: "Displays totals and coverage, not mocked numbers."
#
# WHAT THIS FILE IS
#   The Week 1 guide planned a React card fed by GET /api/overview?period=2026-10.
#   The repo is Streamlit and Dev 1 said tools are plain Python functions (Q3), so there is
#   no HTTP route: build_overview(con, "2026-10") returns the SAME JSON-shaped dict the route
#   would have sent, and app.py's show_overview() only formats and displays it.
#
#       build_overview(con, "2026-10")
#           -> {"state": "ready", "spending_cents": 3700, "spending_label": "$37.00 spent",
#               "expense_count": 3, "refund_count": 1,
#               "coverage": {"status": "complete", "text": "Oct 1 - Oct 31, 2026", ...},
#               "excluded": [{"transaction_id": "T5", "reason": "transfer", "amount_cents": -20000},
#                            {"transaction_id": "T6", "reason": "income", "amount_cents": 200000}],
#               "merchants": [{"merchant": "Amazon", "spending_cents": 2500, "count": 1, ...},
#                             {"merchant": "Starbucks", "spending_cents": 1200, "count": 2, ...}],
#               ...}
#
# RULES (from the guide's "non-negotiables")
#   1. Every number comes from the ticket 4 tools. Nothing here adds, subtracts or averages
#      money for display; the only arithmetic is the reconciliation CHECK below, which never
#      changes a value - it refuses to show the card if the tools disagree with each other.
#   2. Coverage and exclusions are part of the data, so the card can't forget to show them.
#   3. Every amount carries a result_id, so ticket 7's X-Ray can open its receipts
#      (tools.explain_total(con, result_id)).
#   4. Formatting goes through one helper from integer cents (money.format_cents).
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/overview.py (NEW file)
#   Uses:      compass/tools.py   -> merchant_summary, category_totals, category_summary,
#                                    net_cash_flow, get_transactions (tickets 3 + 4)
#              compass/money.py   -> format_cents, spending_label (ticket 1)
#   Used by:   app.py show_overview() (ticket 5), scripts/dump_overview_artifact.py,
#              tests/python/test_overview.py, tests/python/test_overview_app.py
#   Reads the database only through the tools, plus one read-only SELECT for the list of
#   months and accounts (not money).

from __future__ import annotations

import sqlite3
from collections import Counter
from datetime import date, timedelta
from typing import Any

from compass.money import format_cents, spending_label
from compass.tool_contracts import GET_TRANSACTIONS_MAX_LIMIT, MAX_LABEL_LEN, ToolError
from compass import tools

OVERVIEW_TOP_N = 10
# Merchant rows shown on the card. More than this -> merchants_truncated=True and the card
# says "more merchants not shown"; the headline total still counts every merchant.

ERROR_RECONCILIATION = "overview_reconciliation_failed"
# The card's own error code, in the same envelope shape as the tool errors
# ({error, tool, message, details}). Deliberately NOT added to tool_contracts.ERROR_CODES:
# that list is the model-tool contract Dev 4 builds against, and this error never reaches
# the model.

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December")


class OverviewError(Exception):
    """The tools returned numbers that don't agree, so the card must not show any of them.

    e.envelope -> {"error": "overview_reconciliation_failed", "tool": "overview",
                   "message": "...", "details": [{"loc": [...], "msg": "...", "input": ...}]}
    """

    def __init__(self, message: str, details: list[dict]):
        super().__init__(message)
        self.envelope = {"error": ERROR_RECONCILIATION, "tool": "overview",
                         "message": message, "details": details}


# ---------------------------------------------------------------------------
# Months and labels
# ---------------------------------------------------------------------------

def month_period(month: str) -> tuple[date, date]:
    """'2026-10' -> (date(2026, 10, 1), date(2026, 11, 1)). End is exclusive, like the tools.

        month_period("2026-12") -> (date(2026, 12, 1), date(2027, 1, 1))
        month_period("2026-13") -> ValueError
    """
    if len(month) != 7 or month[4] != "-":
        raise ValueError(f"month must look like YYYY-MM, got {month!r}")
    start = date(int(month[:4]), int(month[5:]), 1)
    # date() itself rejects month 13 or 0.
    end = date(start.year + 1, 1, 1) if start.month == 12 else date(start.year, start.month + 1, 1)
    return start, end


def month_label(month: str) -> str:
    """'2026-10' -> 'October 2026'."""
    start, _ = month_period(month)
    return f"{MONTH_NAMES[start.month - 1]} {start.year}"


def available_months(con: sqlite3.Connection) -> list[str]:
    """Every month from the first to the last transaction, oldest first, gaps included.

        T1-T7 fixture (Oct 3 .. Nov 4) -> ['2026-10', '2026-11']
        empty database                 -> []
    A month with no rows between two months that have rows is still listed, so the card
    can say "No transactions in ..." instead of the month silently disappearing.
    """
    first, last = con.execute("SELECT MIN(posted_date), MAX(posted_date) FROM transactions").fetchone()
    if first is None:
        return []
    months = []
    year, month = int(first[:4]), int(first[5:7])
    while f"{year:04d}-{month:02d}" <= last[:7]:
        months.append(f"{year:04d}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def _day(d: date) -> str:
    """date(2026, 10, 1) -> 'Oct 1' (no leading zero, works on Windows too)."""
    return f"{MONTH_NAMES[d.month - 1][:3]} {d.day}"


def date_range_text(first: date, last: date) -> str:
    """Both ends INCLUDED. (Oct 1, Oct 31) -> 'Oct 1 - Oct 31, 2026'."""
    if first.year != last.year:
        return f"{_day(first)}, {first.year} - {_day(last)}, {last.year}"
    return f"{_day(first)} - {_day(last)}, {last.year}"


# ---------------------------------------------------------------------------
# Display helpers (formatting only, integer cents in, text out)
# ---------------------------------------------------------------------------

def money_text(cents: int | None) -> str:
    """The card's one formatting helper. 3700 -> '$37.00'; None (no average) -> 'n/a'."""
    return "n/a" if cents is None else format_cents(cents)


def headline_text(spending_cents: int) -> str:
    """3700 -> '$37.00 spent'; -1500 -> 'Net refund $15.00' (never '-$15.00 spent')."""
    label = spending_label(spending_cents)
    return label[0].upper() + label[1:]


def excluded_text(excluded: list[dict]) -> str:
    """[transfer, income] -> '2 items excluded from spending (1 income, 1 transfer)'.

    Counts rows by reason; it does not add their amounts (the card lists each amount instead).
    """
    if not excluded:
        return "No items excluded from spending"
    counts = Counter(row["reason"] for row in excluded)
    parts = ", ".join(f"{counts[reason]} {reason}" for reason in sorted(counts))
    noun = "item" if len(excluded) == 1 else "items"
    return f"{len(excluded)} {noun} excluded from spending ({parts})"


# ---------------------------------------------------------------------------
# The card's data
# ---------------------------------------------------------------------------

def _line_result_id(con: sqlite3.Connection, start: date, end: date, group: str,
                    key: str, expected_cents: int) -> str | None:
    """A result_id for ONE merchant/category row, so ticket 7 can X-Ray just that row.

    Runs the single-row summary (merchant_summary(merchant="Amazon") ...) and checks it
    gives the same total as the row on the card. None if the name can't be sent as a tool
    argument (longer than 80 characters): the row is still shown, just without a drilldown.
    """
    if len(key) > MAX_LABEL_LEN:
        return None
    if group == "merchant":
        single = tools.merchant_summary(con, start, end, merchant=key, top_n=1)
    else:
        single = tools.category_summary(con, start, end, category=key, top_n=1)
    if single.total_spending_cents != expected_cents:
        raise OverviewError(
            f"The {group} row for {key!r} does not match its own drilldown.",
            [{"loc": [group, key], "msg": "row total != single-row summary total",
              "input": {"row": expected_cents, "drilldown": single.total_spending_cents}}])
    return single.result_id


def _lines(con, start, end, summary, group: str) -> list[dict]:
    """SummaryResult lines -> plain dicts for the card's table."""
    return [{
        group: line.key,
        "spending_cents": line.spending_cents,
        "count": line.count,
        "expense_count": line.expense_count,
        "refund_count": line.refund_count,
        "average_expense_cents": line.average_expense_cents,
        "evidence_ids": list(line.evidence_ids),
        "result_id": _line_result_id(con, start, end, group, line.key, line.spending_cents),
    } for line in summary.lines]


def _check(merchants, categories, cash) -> None:
    """Refuse to show the card if the tools disagree. This CHECKS, it never fixes a number.

    1. Merchant total == category total == spending inside net cash flow.
    2. Rows add up to the total (when no rows were cut off by top_n).
    3. net = income - spending.
    """
    problems = []
    if not merchants.total_spending_cents == categories.total_spending_cents == cash.spending_cents:
        problems.append({"loc": ["spending_cents"], "msg": "tools disagree on total spending",
                         "input": {"merchant_summary": merchants.total_spending_cents,
                                   "category_totals": categories.total_spending_cents,
                                   "net_cash_flow": cash.spending_cents}})
    for name, summary in (("merchants", merchants), ("categories", categories)):
        if not summary.lines_truncated:
            row_sum = sum(line.spending_cents for line in summary.lines)
            if row_sum != summary.total_spending_cents:
                problems.append({"loc": [name], "msg": "rows do not add up to the total",
                                 "input": {"rows": row_sum, "total": summary.total_spending_cents}})
    if cash.net_cents != cash.income_cents - cash.spending_cents:
        problems.append({"loc": ["cash_flow", "net_cents"], "msg": "net != income - spending",
                         "input": {"income": cash.income_cents, "spending": cash.spending_cents,
                                   "net": cash.net_cents}})
    if problems:
        raise OverviewError("The spending numbers did not reconcile, so none are shown.", problems)


def _coverage(con, start: date, end: date, cov, activity: list[date]) -> dict:
    """What the card says about how complete the month's data is.

    status 'complete' -> an import covers the whole month          "Oct 1 - Oct 31, 2026"
    status 'partial'  -> imports cover only part of it             "Nov 1 - Nov 4, 2026"
    status 'unknown'  -> no import coverage recorded (e.g. CSVs from the repo's importer,
                         which doesn't fill import_coverage yet): show the activity dates and
                         say coverage is unverified - never claim the month is complete.
    Missing days are never treated as $0 spending.
    """
    accounts = [r[0] for r in con.execute(
        "SELECT DISTINCT account_id FROM transactions WHERE posted_date >= ? AND posted_date < ? "
        "ORDER BY account_id", (start.isoformat(), end.isoformat()))]
    if cov.covered_start is None:
        status = "unknown"
        text = (date_range_text(activity[0], activity[-1]) + " (activity dates; coverage unverified)"
                if activity else "No import covers this month")
        first = last = None
    else:
        first = max(cov.covered_start, start)
        last = min(cov.covered_end, end) - timedelta(days=1)
        # covered_end is exclusive: Nov 5 -> show "Nov 4". Clipped to the month itself.
        status = "complete" if cov.complete else "partial"
        text = date_range_text(first, last)
    return {"status": status, "text": text,
            "covered_first_day": first.isoformat() if first else None,
            "covered_last_day": last.isoformat() if last else None,
            "accounts": accounts}


def build_overview(con: sqlite3.Connection, month: str, *, top_n: int = OVERVIEW_TOP_N) -> dict:
    """Everything the overview card shows for one month, as plain JSON-ready values.

    Raises ToolError (a tool rejected the call) or OverviewError (the tools disagreed);
    the card shows either as its error state. state is 'empty' when the month has no rows
    at all, 'ready' otherwise.
    """
    start, end = month_period(month)
    merchants = tools.merchant_summary(con, start, end, top_n=top_n)
    categories = tools.category_totals(con, start, end)
    cash = tools.net_cash_flow(con, start, end)
    listing = tools.get_transactions(con, start, end, limit=GET_TRANSACTIONS_MAX_LIMIT)
    # listing is only used to show each excluded row's own amount and the activity dates.
    _check(merchants, categories, cash)

    amounts = {row.id: row.amount_cents for row in listing.rows}
    excluded = [{"transaction_id": e.transaction_id, "reason": e.reason,
                 "amount_cents": amounts.get(e.transaction_id)}
                for e in merchants.excluded]
    # amount_cents None only if the month has > 500 rows and this one wasn't listed.
    activity = [row.posted_date for row in listing.rows]
    empty = not merchants.evidence_ids and not merchants.excluded

    return {
        "state": "empty" if empty else "ready",
        "month": month,
        "period": {"start": start.isoformat(), "end": end.isoformat(), "label": month_label(month)},
        "result_id": merchants.result_id,
        "spending_cents": merchants.total_spending_cents,
        "spending_label": headline_text(merchants.total_spending_cents),
        "gross_expense_cents": merchants.gross_expense_cents,
        "refunds_cents": merchants.refunds_cents,
        "expense_count": merchants.expense_count,
        "refund_count": merchants.refund_count,
        "average_expense_cents": merchants.average_expense_cents,
        "evidence_ids": list(merchants.evidence_ids),
        "cash_flow": {"result_id": cash.result_id, "income_cents": cash.income_cents,
                      "spending_cents": cash.spending_cents, "net_cents": cash.net_cents,
                      "income_count": cash.income_count,
                      "excluded": [{"transaction_id": e.transaction_id, "reason": e.reason}
                                   for e in cash.excluded]},
        "coverage": _coverage(con, start, end, merchants.coverage, activity),
        "excluded": excluded,
        "excluded_text": excluded_text(excluded),
        "merchants": _lines(con, start, end, merchants, "merchant"),
        "merchants_truncated": merchants.lines_truncated,
        "categories": _lines(con, start, end, categories, "category"),
        "categories_truncated": categories.lines_truncated,
        "transactions_truncated": listing.truncated,
    }


def safe_build_overview(con: sqlite3.Connection, month: str) -> tuple[dict | None, dict | None]:
    """(data, None) on success, (None, error_envelope) on a ToolError or OverviewError.

    The Streamlit card calls this so a failure always becomes the error state, never a
    stack trace and never a half-drawn card.
    """
    try:
        return build_overview(con, month), None
    except ToolError as exc:
        return None, exc.envelope
    except OverviewError as exc:
        return None, exc.envelope


def overview_rows(data: dict, group: str) -> list[dict[str, Any]]:
    """Table rows for st.dataframe: formatted text only, in the tools' order
    (biggest spending first, ties by name)."""
    key = "merchants" if group == "merchant" else "categories"
    return [{
        group.capitalize(): row[group],
        "Spending": money_text(row["spending_cents"]),
        "Purchases": row["expense_count"],
        "Refunds": row["refund_count"],
        "Average purchase": money_text(row["average_expense_cents"]),
        "Source ID": row["result_id"] or "n/a",
    } for row in data[key]]


def excluded_rows(data: dict) -> list[dict[str, Any]]:
    """Table rows for the exclusions list: id, reason and the row's own signed amount."""
    return [{"Transaction": row["transaction_id"], "Reason": row["reason"],
             "Amount": money_text(row["amount_cents"])} for row in data["excluded"]]
