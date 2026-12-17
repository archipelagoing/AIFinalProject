# compass/xray.py
#
# Ticket CMP-1114-D2-02 (Gate 2): the Financial X-Ray - the data behind "tap an amount,
# see exactly which transactions make it up".
# Acceptance: "Every displayed total opens verifiable breakdown."
#
# WHAT THIS FILE IS
#   The Week 1 guide planned GET /api/xray/{result_id} feeding a React drawer. The repo is
#   Streamlit and tools are plain Python functions (Dev 1, Q3), so - like ticket 5's
#   build_overview() - build_xray() returns the SAME JSON-shaped dict the route would have
#   sent, and app.py only formats and displays it.
#
#       build_xray(con, {"label": "Spending, October 2026", "result_id": "res_9b0d33e1aa42",
#                        "headline_cents": 3700, "measure": "spending", "scope": {},
#                        "period": {"start": "2026-10-01", "end": "2026-11-01"}})
#           -> {"state": "ready", "headline_cents": 3700,
#               "included": [T1 $5.75, T2 $6.25, T3 $40.00, T4 -$15.00 (refund)],
#               "excluded": [T5 transfer, T6 income],
#               "coverage": {"status": "complete", "text": "Oct 1 - Oct 31, 2026", ...},
#               "reconciliation": {"sum_included_cents": 3700, "headline_cents": 3700,
#                                  "matches": true}, "stale": false, ...}
#
# RULES (the guide's non-negotiables)
#   1. Rebuild from STORED evidence (ticket 3's explain_total), never a fresh, different
#      query - a fresh query could silently disagree with what was shown.
#   2. Reconciliation runs every time: included rows must add up to the displayed headline
#      AND to explain_total's own recomputed sum. A mismatch blocks the panel (no rows shown).
#   3. Exclusions and coverage are always part of the data ("None" when empty).
#   4. Rows the user re-classified are marked "(changed by you)".
#   5. No money arithmetic of its own: sums come from compass/spending.py (ticket 4), text
#      from money.format_cents (ticket 1). Showing a row "in spending terms" is only a sign
#      flip of one row's own amount.
#
# BUILT WITHOUT WAITING ON DEV 1 / DEV 4 (see ccl_d2t7.txt, session [2])
#   - The shared ExplainResult contract is NOT changed. Everything extra is computed here.
#   - The error code is local (same pattern as ticket 5's overview_reconciliation_failed) and
#     NOT added to tool_contracts.ERROR_CODES until Dev 1 approves a name.
#   - Stale detection needs no schema change: the current rows of the result's period/scope
#     are compared with the stored evidence (membership + classification). A stored
#     data_version per result_id (Dev 1, Q3) can replace this later.
#   - The panel style / dialog vs container is Dev 4's call; all display code is in app.py.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/xray.py (NEW file)
#   Uses:      compass/tools.py      -> explain_total (ticket 3, unchanged)
#              compass/evidence.py   -> coverage_for, _period_rows, _spending_row (tickets 3-6)
#              compass/spending.py   -> spending_stats, cash_flow_stats (ticket 4)
#              compass/overview.py   -> month labels, money_text, coverage text (ticket 5)
#   Ticket 15 (CMP-1121-D2-01) adds explain() + one reconciliation rule per card type at the
#   end of this file (Wrapped cards and awards); build_xray() above is unchanged.
#   Used by:   app.py show_xray(), scripts/dump_xray_artifact.py,
#              tests/python/test_xray.py, tests/python/test_xray_app.py

from __future__ import annotations

import json
import logging
import sqlite3
from collections import Counter
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from compass import evidence, overview, tools
from compass.analytics import LedgerRow
from compass.evidence import data_version
from compass.money import format_cents, pct_change, spending_cents
from compass.spending import SpendingRow, cash_flow_stats, spending_stats
from compass.tool_contracts import DateRange, ToolError

XRAY_PAGE_SIZE = 50  # PLACEHOLDER (Dev 4 Q7): page size
# Rows per page for long lists. Counts and sums are ALWAYS over the full set.

ERROR_RECONCILIATION = "xray_reconciliation_failed"
# PLACEHOLDER (Dev 1 Q2): local error code, same envelope shape as tool errors ({error, tool, message, details}).
# DRAFT name: Dev 1 decides whether it joins tool_contracts.ERROR_CODES as
# "reconciliation_failed" (ccl_d2t7.txt, Dev 1 Q2).

MEASURES = ("spending", "net")
# What a headline measures:
#   "spending" -> summary tools: expenses minus refunds, shown positive   ($37.00)
#   "net"      -> net_cash_flow: income minus spending, signed            ($1,963.00)

SPENDING_KINDS = ("expense", "refund")
NET_KINDS = ("expense", "refund", "income")
# Which effective types each measure counts. Same rules as spending.py / money.py.

REASON_TEXT = {
    "transfer": "transfer between your accounts",
    "income": "income, not spending",
    "unknown": "not classified yet",
}
# PLACEHOLDER (Dev 4 Q5): plain-language reasons, draft wording. Never show raw codes.


class XRayError(Exception):
    """The receipts don't add up to what was shown, so the panel must not show any rows."""

    def __init__(self, message: str, details: list[dict]):
        super().__init__(message)
        self.envelope = {"error": ERROR_RECONCILIATION, "tool": "xray",
                         "message": message, "details": details}


# ---------------------------------------------------------------------------
# Targets: every amount on a screen, with what's needed to open its X-Ray
# ---------------------------------------------------------------------------

def _target(key: str, label: str, result_id: str | None, headline_cents: int | None,
            measure: str, scope: dict, period: dict) -> dict:
    return {"key": key, "label": label, "result_id": result_id,
            "headline_cents": headline_cents, "measure": measure,
            "scope": dict(scope), "period": {"start": period["start"], "end": period["end"]}}


def overview_targets(data: dict) -> list[dict]:
    """Every dollar amount on ticket 5's overview card -> one X-Ray target each.

        overview_targets(build_overview(con, "2026-10"))
            -> [Spending $37.00, Net cash flow $1,963.00,
                Amazon $25.00, Starbucks $12.00, Shopping $25.00, Coffee $12.00]
    The empty card shows no amounts, so it has no targets.
    """
    if data.get("state") != "ready":
        return []
    period, month = data["period"], data["period"]["label"]
    cash = data["cash_flow"]
    targets = [
        _target("spending", f"Spending, {month}", data["result_id"], data["spending_cents"],
                "spending", {}, period),
        _target("net_cash_flow", f"Net recorded cash flow, {month}", cash["result_id"],
                cash["net_cents"], "net", {}, period),
    ]
    for group, rows in (("merchant", data["merchants"]), ("category", data["categories"])):
        for row in rows:
            targets.append(_target(f"{group}:{row[group]}", f"{row[group]} ({group}), {month}",
                                   row["result_id"], row["spending_cents"], "spending",
                                   {group: row[group]}, period))
            # result_id None (name > 80 chars) -> the panel says "no drilldown", never guesses.
    return targets


def compare_targets(result: Any) -> list[dict]:
    """Ticket 6: the two period totals of a compare_periods result -> X-Ray targets.

    A missing period or a covered $0 period has source_result_id None -> state "no_data".
    """
    scope = {} if result.scope == "all" else {result.scope: result.name}
    targets = []
    for side in ("a", "b"):
        value = getattr(result, side)
        period = {"start": value.period.start.isoformat(), "end": value.period.end.isoformat()}
        name = result.name or "All spending"
        targets.append(_target(f"compare:{side}", f"{name}, {period['start']} to {period['end']}",
                               value.source_result_id, value.total_cents, "spending", scope, period))
    return targets


# ---------------------------------------------------------------------------
# Building one X-Ray
# ---------------------------------------------------------------------------

_ROWS_BY_ID_SQL = """
SELECT d.id, d.posted_date, d.description, d.amount_cents, d.effective_type,
       d.effective_category, d.has_correction, m.merchant
FROM transaction_details d
JOIN transaction_merchants m ON m.transaction_id = d.id
WHERE d.id IN ({marks})
"""
# Looks up the evidence rows by ID only (no period/category filter): this is "what do the
# receipts point at", not a new question. Values are passed as ? parameters.


def _rows_by_id(con: sqlite3.Connection, ids: list[str]) -> dict[str, sqlite3.Row]:
    if not ids:
        return {}
    sql = _ROWS_BY_ID_SQL.format(marks=",".join("?" * len(ids)))
    return {r["id"]: r for r in con.execute(sql, ids).fetchall()}


def _display_cents(measure: str, row: sqlite3.Row) -> int:
    """Spending X-Ray: purchases positive, refunds negative, so the column visibly sums to
    the headline (T1 -575 -> 575, T4 +1500 -> -1500). Net X-Ray: the bank's signed amount."""
    return -row["amount_cents"] if measure == "spending" else row["amount_cents"]


def _row(measure: str, row: sqlite3.Row) -> dict:
    corrected = bool(row["has_correction"])
    cents = _display_cents(measure, row)
    return {
        "id": row["id"],
        "date": row["posted_date"],
        "description": row["description"],
        "merchant": row["merchant"],
        "category": row["effective_category"],
        "category_text": row["effective_category"] + (" (changed by you)" if corrected else ""),
        # PLACEHOLDER (Dev 4 Q6): how corrected rows are marked.
        "type": row["effective_type"],
        "amount_cents": row["amount_cents"],        # raw signed cents stay in the JSON
        "display_cents": cents,
        "display_text": overview.money_text(cents),
        "corrected": corrected,
    }


def _excluded_row(row: sqlite3.Row, reason: str) -> dict:
    return {"id": row["id"], "date": row["posted_date"], "description": row["description"],
            "merchant": row["merchant"], "amount_cents": row["amount_cents"],
            "amount_text": overview.money_text(row["amount_cents"]),
            "reason": reason, "reason_text": REASON_TEXT.get(reason, reason),
            "corrected": bool(row["has_correction"])}


def excluded_summary(excluded: list[dict]) -> str:
    """[transfer, income] -> '2 excluded (1 income, 1 transfer)'; [] -> 'None'."""
    if not excluded:
        return "None"
    counts = Counter(row["reason"] for row in excluded)
    return f"{len(excluded)} excluded (" + ", ".join(f"{counts[r]} {r}" for r in sorted(counts)) + ")"


def _recomputed(measure: str, rows: list[sqlite3.Row]) -> int:
    """The headline rebuilt from the included rows by spending.py (never added up here)."""
    srows = [SpendingRow(id=r["id"], posted_date=r["posted_date"], kind=r["effective_type"],
                         amount_cents=r["amount_cents"], merchant=r["merchant"],
                         category=r["effective_category"]) for r in rows]
    if measure == "spending":
        return spending_stats(srows).total_spending_cents
    return cash_flow_stats(srows).net_cents


def _stale_rows(con: sqlite3.Connection, target: dict, period: DateRange,
                included: list[sqlite3.Row], excluded: list[tuple[sqlite3.Row, str]]) -> list[dict]:
    """Rows whose data changed since the result was made. [] = not stale.

    PLACEHOLDER (Dev 1 Q3): stand-in for a stored data_version per result_id. Three checks:
      1. an included row is no longer a counted type (e.g. T1 re-classified as transfer)
      2. an excluded row's type no longer matches its recorded reason
      3. the result's period + scope now holds a different set of rows (a new import, or
         a category change moving a row in or out - e.g. T3 Shopping -> Gifts)
    """
    counted = SPENDING_KINDS if target["measure"] == "spending" else NET_KINDS
    changed = [{"id": r["id"], "why": f"now '{r['effective_type']}', no longer counted"}
               for r in included if r["effective_type"] not in counted]
    changed += [{"id": r["id"], "why": f"now '{r['effective_type']}', was excluded as '{reason}'"}
                for r, reason in excluded if r["effective_type"] != reason]
    scope = target.get("scope") or {}
    current = {r["id"] for r in evidence._period_rows(con, period, category=scope.get("category"),
                                                      merchant=scope.get("merchant"))}
    stored = {r["id"] for r in included} | {r["id"] for r, _ in excluded}
    changed += [{"id": tid, "why": "now belongs to this total"} for tid in sorted(current - stored)]
    changed += [{"id": tid, "why": "no longer belongs to this total"} for tid in sorted(stored - current)]
    return changed


def _base(target: dict) -> dict:
    return {"state": None, "key": target.get("key"), "label": target["label"],
            "result_id": target["result_id"], "measure": target["measure"],
            "headline_cents": target["headline_cents"],
            "headline_text": overview.money_text(target["headline_cents"]),
            "included": [], "included_count": 0,
            "page": {"page": 1, "page_size": XRAY_PAGE_SIZE, "pages": 1},
            "excluded": [], "excluded_count": 0, "excluded_text": "None",
            "coverage": None, "reconciliation": None, "stale": False, "changed_rows": [],
            "error": None}


def build_xray(con: sqlite3.Connection, target: dict, *, page: int = 1,
               page_size: int = XRAY_PAGE_SIZE) -> dict:
    """Everything the X-Ray panel shows for one displayed amount.

    states:
      "ready"    rows add up exactly to the headline - show the breakdown
      "no_data"  nothing to explain (missing period / covered $0 / no result_id)
      "stale"    the data changed since this amount was made - offer recompute, no rows
      "error"    evidence missing or reconciliation failed - error envelope, no rows
    """
    if target["measure"] not in MEASURES:
        raise ValueError(f"unknown measure {target['measure']!r}")
    if page_size < 1 or page < 1:
        raise ValueError("page and page_size start at 1")
    out = _base(target)
    if target["result_id"] is None:
        out["state"] = "no_data"
        return out

    try:
        explained = tools.explain_total(con, target["result_id"])
    except ToolError as exc:
        out.update(state="error", error=exc.envelope)
        return out

    period = DateRange(start=date.fromisoformat(target["period"]["start"]),
                       end=date.fromisoformat(target["period"]["end"]))
    ids = list(explained.evidence_ids) + [e.transaction_id for e in explained.excluded]
    by_id = _rows_by_id(con, ids)
    included = [by_id[tid] for tid in explained.evidence_ids]
    excluded = [(by_id[e.transaction_id], e.reason) for e in explained.excluded]
    # by_id[...] can't miss: evidence rows REFERENCE transactions (foreign keys on).

    changed = _stale_rows(con, target, period, included, excluded)
    if changed:
        out.update(state="stale", stale=True, changed_rows=changed)
        return out

    try:
        sum_included = _check(target, period, explained.included_sum_cents, included, excluded)
    except XRayError as exc:
        out.update(state="error", error=exc.envelope)
        return out

    rows = [_row(target["measure"], r) for r in included]
    pages = max(1, -(-len(rows) // page_size))
    # Ceiling division with integers only: 4 rows, 50 per page -> 1 page; 101 -> 3.
    page = min(page, pages)
    ex_rows = [_excluded_row(r, reason) for r, reason in excluded]
    start, end = period.start, period.end
    # Every row of the month, as on the overview card, so both show the same activity dates.
    activity = [date.fromisoformat(r[0]) for r in con.execute(
        "SELECT posted_date FROM transactions WHERE posted_date >= ? AND posted_date < ? ORDER BY posted_date",
        (start.isoformat(), end.isoformat()))]
    out.update(
        state="ready",
        included=rows[(page - 1) * page_size: page * page_size],
        included_count=len(rows),
        page={"page": page, "page_size": page_size, "pages": pages},
        excluded=ex_rows,
        excluded_count=len(ex_rows),
        excluded_text=excluded_summary(ex_rows),
        coverage=overview._coverage(con, start, end, evidence.coverage_for(con, period), activity),
        reconciliation={"sum_included_cents": sum_included,
                        "headline_cents": target["headline_cents"], "matches": True,
                        "text": f"Included rows add up to {overview.money_text(sum_included)}"},
    )
    return out


def _check(target: dict, period: DateRange, explain_sum: int,
           included: list[sqlite3.Row], excluded: list[tuple[sqlite3.Row, str]]) -> int:
    """Server-side reconciliation. Returns the recomputed headline or raises XRayError.

    1. spending.py's total of the included rows == the displayed headline
    2. it also agrees with explain_total's own signed sum (spending = -sum, net = sum)
    3. every receipt is dated inside the result's period
    """
    recomputed = _recomputed(target["measure"], included)
    from_explain = -explain_sum if target["measure"] == "spending" else explain_sum
    problems = []
    if recomputed != target["headline_cents"]:
        problems.append({"loc": ["headline_cents"], "msg": "included rows != displayed headline",
                         "input": {"included": recomputed, "headline": target["headline_cents"]}})
    if recomputed != from_explain:
        problems.append({"loc": ["included_sum_cents"], "msg": "included rows != explain_total sum",
                         "input": {"included": recomputed, "explain_total": from_explain}})
    outside = [r["id"] for r in included + [r for r, _ in excluded]
               if not period.start.isoformat() <= r["posted_date"] < period.end.isoformat()]
    if outside:
        problems.append({"loc": ["period"], "msg": "receipts dated outside the period",
                         "input": outside})
    if problems:
        raise XRayError("The receipts do not add up to the amount shown, so no breakdown is shown.",
                        problems)
    return recomputed


# ---------------------------------------------------------------------------
# Display helpers (formatting only)
# ---------------------------------------------------------------------------

def included_table(xray: dict) -> list[dict[str, Any]]:
    """Rows for st.dataframe: Date | Merchant | Category | Amount (spending terms) | Note."""
    return [{"Date": r["date"], "Merchant": r["merchant"], "Category": r["category_text"],
             "Amount": r["display_text"], "Note": "refund" if r["type"] == "refund" else "",
             "Transaction": r["id"]} for r in xray["included"]]


def excluded_table(xray: dict) -> list[dict[str, Any]]:
    """Rows for st.dataframe: Date | Merchant | Amount (signed) | Why it's not counted."""
    return [{"Date": r["date"], "Merchant": r["merchant"], "Amount": r["amount_text"],
             "Why not counted": r["reason_text"], "Transaction": r["id"]} for r in xray["excluded"]]


# ===========================================================================
# Ticket CMP-1121-D2-01 (ticket 15, Gate 4): Financial X-Ray for every Wrapped card
# ===========================================================================
#
# Acceptance: "Seven-card source inspection works." Scope: "Connect all cards and awards to
# drilldown, not just overview."
#
#   explain(con, "insight", card_id)
#       -> {"state": "ready", "title": "Top category", "headline_text": "Shopping - 67.6% ...",
#           "groups": [{"reason": "numerator",   "label": "Shopping (part)", rows T3, T4 = $25.00},
#                      {"reason": "denominator", "label": "All spending",    rows T1-T4 = $37.00}],
#           "excluded": [T5 transfer, T6 income],
#           "check": {"recomputed": "67.6", "shown": "67.6", "matches": True,
#                     "text": "Check: $25.00 / $37.00 = 67.6% OK"}, ...}
#
# RULES (Week 2 guide, ticket 15, section 9)
#   1. Rebuild from STORED evidence rows only (the guide's XRAY_SQL); never re-run the metric.
#   2. One reconciliation rule per card TYPE, run every time a card is shown:
#        money      spending of the included rows = headline cents (+ merchant/category scope)
#        count      number of included expense rows = metric (Most Loyal, What If based_on)
#        single     exactly 1 included expense row, and its amount = metric
#        refund     included refund rows add up to the metric (Refund Hero; not in the guide's
#                   table, added because the award exists)
#        pct_mom    pct_change(previous_period rows, current_period rows) = shown %
#        pct_share  numerator rows / denominator rows = shown %
#        streak     included expense dates are consecutive days, and how many = metric
#      Every rule also checks the rows' type, scope (merchant / category) and dates, so a
#      re-categorised row (T3 Shopping -> Gifts) breaks the check even if the sum is unchanged.
#   3. Fail closed: mismatch, stale data, missing evidence or an unknown rule -> state "hidden",
#      no headline, the guide's text, one log line. The headline is never "fixed".
#   4. Exclusions and corrections in plain words (REASON_TEXT, "(changed by you)").
#   5. No arithmetic of its own: sums via money.spending_cents, percents via money.pct_change
#      and the same Decimal share rule as wrapped.category_shares.
#
# BUILT WITHOUT WAITING (ccl_d2t15.txt, B3-B7)
#   * The seven-card list is the guide's (pending Dev 4 / product). The rule lives in each
#     card's payload, so swapping a card needs no change here.
#   * The returned dict carries the fields Dev 4 asked for (period, coverage status, metric
#     definition, displayed value, included ids, excluded rows + reasons, corrections).
#   * ERROR_CARD_HIDDEN is a local code, like ERROR_RECONCILIATION, until Dev 1 approves a name.

log = logging.getLogger("compass.xray")

ERROR_CARD_HIDDEN = "xray_card_hidden"
# PLACEHOLDER (Dev 1): local reason code in the log line; not in tool_contracts.ERROR_CODES.

OWNER_TYPES = ("insight", "message", "tool_result")   # the evidence table's CHECK list

HIDDEN_TEXT = "These sources don't add up, so this card is hidden."
STALE_TEXT = ("Your data changed after this card was made, so it is hidden until the cards "
              "are regenerated.")
MISSING_TEXT = "This card has no saved sources, so it is hidden."
# Guide wording for the mismatch case; the other two say WHY in the same plain style.

RULE_DEFINITIONS = {
    "money": "purchases minus refunds of the rows below",
    "count": "number of purchases (expense rows) below",
    "single": "one purchase: the row below",
    "refund": "refunds below, added up",
    "pct_mom": "change from the earlier month's spending to this month's",
    "pct_share": "this category's spending divided by all spending",
    "streak": "consecutive days with at least one purchase",
}
GROUP_ORDER = ("previous_period", "current_period", "numerator", "denominator", None)
# The order the X-Ray lists a card's row groups: earlier month first, the part before the whole.
REASON_LABELS = {"numerator": "{category} (part)", "denominator": "All spending",
                 "previous_period": "{prev_label}", "current_period": "{label}", None: "Sources"}
AWARD_METRIC_RULES = {"visit_count": "count", "largest_expense_cents": "single",
                      "refund_cents": "refund", "net_spend_cents": "money"}
# Ticket 12's award metrics -> card types. Award payloads don't store a rule, so it is derived.

SHARE_PLACES = Decimal("0.1")     # same rounding as wrapped.category_shares ("67.6")

XRAY_SQL = """
SELECT e.role, e.reason, d.id, d.posted_date, d.effective_type AS kind,
       d.effective_category AS category, m.merchant, d.amount_cents,
       d.has_correction, d.description, d.effective_type, d.effective_category
FROM evidence e
JOIN transaction_details d ON d.id = e.transaction_id
JOIN transaction_merchants m ON m.transaction_id = d.id
WHERE e.owner_type = ? AND e.owner_id = ?
ORDER BY d.posted_date, d.id
"""
# The guide's query. effective_type / effective_category are selected twice so ticket 7's
# _row() / _excluded_row() formatters can be reused unchanged.


def _ledger(r) -> LedgerRow:
    return LedgerRow(r["id"], r["posted_date"], r["kind"], r["category"], r["merchant"],
                     r["amount_cents"])


# ---------------------------------------------------------------------------
# Reconciliation rules: rows in, {"recomputed", "matches", "problems", "text"} out (pure)
# ---------------------------------------------------------------------------

def _result(recomputed, shown, problems: list[str], ok_text: str) -> dict:
    matches = not problems and recomputed == shown
    if not problems and recomputed != shown:
        problems = ["recomputed value differs from the card"]
    text = f"{ok_text} OK" if matches else "Check failed: these rows don't prove the card's number."
    return {"recomputed": recomputed, "shown": shown, "matches": matches, "problems": problems,
            "text": text}


def _scope_problems(rows: list[LedgerRow], scope: dict) -> list[str]:
    out = []
    if scope.get("merchant") is not None:
        out += [f"{r.id} is no longer at {scope['merchant']}" for r in rows if r.merchant != scope["merchant"]]
    if scope.get("category") is not None:
        out += [f"{r.id} is no longer in {scope['category']}" for r in rows if r.category != scope["category"]]
    return out


def _kind_problems(rows: list[LedgerRow], kinds: tuple[str, ...]) -> list[str]:
    return [f"{r.id} is now '{r.kind}'" for r in rows if r.kind not in kinds]


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def rule_money(rows: list[LedgerRow], shown: int, scope: dict | None = None) -> dict:
    """Spending (expenses minus refunds) of the rows = headline cents. T1-T4 -> 3700."""
    problems = _kind_problems(rows, SPENDING_KINDS) + _scope_problems(rows, scope or {})
    if not rows:
        problems.append("no included rows")
    total = spending_cents(rows)
    return _result(total, shown, problems, f"Check: these rows add up to {format_cents(total)}")


def rule_count(rows: list[LedgerRow], shown: int, scope: dict | None = None,
               unit: str = "purchase") -> dict:
    """Number of included expense rows = metric. Most Loyal T1, T2 -> "Check: 2 visits OK"."""
    problems = _kind_problems(rows, ("expense",)) + _scope_problems(rows, scope or {})
    n = len(rows)
    return _result(n, shown, problems, f"Check: {_plural(n, unit)}")


def rule_single(rows: list[LedgerRow], shown: int, scope: dict | None = None) -> dict:
    """Exactly one included expense row, and its amount = metric. T3 -> 4000."""
    problems = _kind_problems(rows, ("expense",)) + _scope_problems(rows, scope or {})
    if len(rows) != 1:
        problems.append(f"{len(rows)} rows, expected exactly 1")
        return _result(None, shown, problems, "")
    cents = -rows[0].amount_cents
    return _result(cents, shown, problems, f"Check: 1 purchase of {format_cents(cents)}")


def rule_refund(rows: list[LedgerRow], shown: int, scope: dict | None = None) -> dict:
    """Included refund rows add up to the metric. Refund Hero T4 -> 1500."""
    problems = _kind_problems(rows, ("refund",)) + _scope_problems(rows, scope or {})
    if not rows:
        problems.append("no included rows")
    total = sum(r.amount_cents for r in rows)
    return _result(total, shown, problems, f"Check: refunds add up to {format_cents(total)}")


def rule_pct_mom(prev: list[LedgerRow], curr: list[LedgerRow], shown: str) -> dict:
    """pct_change(previous_period spending, current_period spending) = shown %.

        S1-S3 (8550) -> T1-T4 (3700) -> "-56.7"   ("Check: ($37.00 - $85.50) / $85.50 = -56.7% OK")
    """
    problems = _kind_problems(prev + curr, SPENDING_KINDS)
    if not prev or not curr:
        problems.append("a period has no rows")
    a, b = spending_cents(prev), spending_cents(curr)
    pct = pct_change(a, b)
    recomputed = None if pct is None else str(pct)
    if recomputed is None:
        problems.append("no baseline")
    return _result(recomputed, shown, problems,
                   f"Check: ({format_cents(b)} - {format_cents(a)}) / {format_cents(a)} = {recomputed}%")


def rule_pct_share(num: list[LedgerRow], den: list[LedgerRow], shown: str, scope: dict | None = None) -> dict:
    """numerator spending / denominator spending = shown share (half-up, 1 decimal).

        Shopping T3, T4 (2500) / T1-T4 (3700) -> "67.6"  ("Check: $25.00 / $37.00 = 67.6% OK")
    """
    problems = _kind_problems(num + den, SPENDING_KINDS) + _scope_problems(num, scope or {})
    den_ids = {r.id for r in den}
    problems += [f"{r.id} is in the part but not in the whole" for r in num if r.id not in den_ids]
    n, d = spending_cents(num), spending_cents(den)
    recomputed = None
    if d > 0:
        recomputed = str((Decimal(n) * 100 / d).quantize(SHARE_PLACES, ROUND_HALF_UP))
    else:
        problems.append("the whole is not above $0")
    return _result(recomputed, shown, problems,
                   f"Check: {format_cents(n)} / {format_cents(d)} = {recomputed}%")


def rule_streak(rows: list[LedgerRow], shown: int) -> dict:
    """Included expense dates are consecutive days, and how many = metric. T1 -> 1 day."""
    problems = _kind_problems(rows, ("expense",))
    days = sorted({date.fromisoformat(r.posted_date) for r in rows})
    gaps = [d for prev, d in zip(days, days[1:]) if (d - prev).days != 1]
    if gaps:
        problems.append("the days are not consecutive")
    if not days:
        problems.append("no included rows")
    n = len(days)
    return _result(n, shown, problems, f"Check: {_plural(n, 'day')} in a row")


def reconcile(rule: str, groups: dict, shown, scope: dict | None = None,
              unit: str = "purchase") -> dict:
    """Run one card type's rule on rows grouped by reason. Unknown rule -> no match (fail closed)."""
    every = [r for rows in groups.values() for r in rows]
    if rule == "money":
        return rule_money(every, shown, scope)
    if rule == "count":
        return rule_count(every, shown, scope, unit)
    if rule == "single":
        return rule_single(every, shown, scope)
    if rule == "refund":
        return rule_refund(every, shown, scope)
    if rule == "streak":
        return rule_streak(every, shown)
    if rule == "pct_mom":
        return rule_pct_mom(groups.get("previous_period", []), groups.get("current_period", []), shown)
    if rule == "pct_share":
        return rule_pct_share(groups.get("numerator", []), groups.get("denominator", []), shown, scope)
    return {"recomputed": None, "shown": shown, "matches": False,
            "problems": [f"unknown rule {rule!r}"], "text": "Check failed: no rule for this card."}


# ---------------------------------------------------------------------------
# explain(): one card's X-Ray from its stored evidence
# ---------------------------------------------------------------------------

def _card_payload(con: sqlite3.Connection, owner_type: str, owner_id: str) -> tuple[str | None, dict | None]:
    if owner_type != "insight":
        return None, None
    found = con.execute("SELECT kind, payload_json FROM insights WHERE id = ?", (owner_id,)).fetchone()
    if found is None:
        return None, None
    return found[0], json.loads(found[1])


def card_rule(kind: str | None, payload: dict) -> tuple[str | None, object, dict]:
    """(rule, shown value, scope) for a saved card or award payload."""
    if "rule" in payload:                                   # ticket 15 metric cards
        return payload["rule"], payload.get("headline"), payload.get("scope") or {}
    if kind == "award" or "metric" in payload:              # ticket 12 awards
        scope = {payload.get("winner_kind", "merchant"): payload.get("winner")}
        return AWARD_METRIC_RULES.get(payload.get("metric")), payload.get("value"), scope
    return None, None, {}


def _period_problems(payload: dict, groups: dict) -> list[str]:
    """Every included row is dated in its card's month (previous_period rows in the month before)."""
    out = []
    for reason, rows in groups.items():
        month = payload.get("prev_month") if reason == "previous_period" else payload.get("month")
        if not month:
            continue
        start, end = overview.month_period(month)
        out += [f"{r.id} is dated outside {month}" for r in rows
                if not start.isoformat() <= r.posted_date < end.isoformat()]
    return out


def _group_label(reason: str | None, payload: dict) -> str:
    month = payload.get("month")
    prev = payload.get("prev_month")
    return REASON_LABELS.get(reason, str(reason)).format(
        category=(payload.get("scope") or {}).get("category", ""),
        label=overview.month_label(month) if month else "",
        prev_label=overview.month_label(prev) if prev else "")


def explain(con: sqlite3.Connection, owner_type: str, owner_id: str) -> dict:
    """Everything a card's "Show sources" expander shows, rebuilt from stored evidence.

    states:
      "ready"   the rule's check passes and the data is unchanged: show the headline + rows
      "hidden"  mismatch / stale / missing evidence / unknown rule: no headline, rows still
                listed (so the user can see why), check text says it failed
    Never raises for a bad card: a broken card is hidden and logged, the page carries on.
    """
    if owner_type not in OWNER_TYPES:
        raise ValueError(f"unknown owner_type {owner_type!r}; expected one of {OWNER_TYPES}")
    kind, payload = _card_payload(con, owner_type, owner_id)
    payload = payload or {}
    rows = con.execute(XRAY_SQL, (owner_type, owner_id)).fetchall()
    included = [r for r in rows if r["role"] == "included"]
    excluded = [r for r in rows if r["role"] == "excluded"]

    groups: dict = {}
    for r in included:
        groups.setdefault(r["reason"], []).append(_ledger(r))
    groups = dict(sorted(groups.items(), key=lambda kv: GROUP_ORDER.index(kv[0])
                         if kv[0] in GROUP_ORDER else len(GROUP_ORDER)))
    rule, shown, scope = card_rule(kind, payload)
    unit = "visit" if payload.get("metric") == "visit_count" else "purchase"

    out = {
        "state": None, "reason": None, "hidden_text": None,
        "owner_type": owner_type, "owner_id": owner_id, "kind": kind,
        "title": payload.get("title", ""), "headline_text": payload.get("headline_text")
        or payload.get("value_text", ""), "sentence": payload.get("sentence", ""),
        "month": payload.get("month"), "period_label":
            overview.month_label(payload["month"]) if payload.get("month") else "",
        "coverage": "full" if payload else None,     # cards and awards are only made for full months
        "metric": {"rule": rule, "definition": RULE_DEFINITIONS.get(rule, ""), "shown": shown},
        "groups": [{"reason": reason, "label": _group_label(reason, payload),
                    "rows": [_row("spending", r) for r in included if r["reason"] == reason],
                    "total_cents": spending_cents(members),
                    "total_text": overview.money_text(spending_cents(members))}
                   for reason, members in groups.items()],
        "included_ids": sorted({r["id"] for r in included}),
        "excluded": [_plain(_excluded_row(r, r["reason"] or r["kind"])) for r in excluded],
        "corrections": sorted({r["id"] for r in rows if r["has_correction"]}),
        "check": None, "stale": False,
    }
    out["excluded_text"] = excluded_summary(out["excluded"])

    if not payload:
        out.update(state="hidden", reason="missing", hidden_text=MISSING_TEXT)
    elif not included:
        out.update(state="hidden", reason="missing", hidden_text=MISSING_TEXT)
    else:
        check = reconcile(rule, groups, shown, scope, unit)
        dates = _period_problems(payload, groups)
        if dates:
            check = {**check, "matches": False, "problems": check["problems"] + dates,
                     "text": "Check failed: these rows don't prove the card's number."}
        out["check"] = check
        stale = bool(payload.get("data_version")) and payload["data_version"] != data_version(con)
        out["stale"] = stale
        if not check["matches"]:
            out.update(state="hidden", reason="mismatch", hidden_text=HIDDEN_TEXT)
        elif stale:
            out.update(state="hidden", reason="stale", hidden_text=STALE_TEXT)
        else:
            out["state"] = "ready"
    if out["state"] == "hidden":
        _log_hidden(out)
    return out


def _plain(row: dict) -> dict:
    """Words, never codes: an unknown reason code becomes a generic sentence (and is logged)."""
    if row["reason"] not in REASON_TEXT:
        log.warning("xray_unknown_reason code=%s", row["reason"])
        row = {**row, "reason_text": "not counted for this card"}
    return row


def _log_hidden(x: dict) -> None:
    """One line per hidden card: ids, rule and totals only. Never merchants, descriptions or rows."""
    check = x.get("check") or {}
    log.warning("%s owner=%s rule=%s reason=%s recomputed=%s shown=%s", ERROR_CARD_HIDDEN,
                x["owner_id"], x["metric"]["rule"], x["reason"], check.get("recomputed"),
                x["metric"]["shown"])


def check_rows(rule: str, rows: list[LedgerRow], shown, scope: dict | None = None) -> dict:
    """The same rules for an in-memory result that isn't saved (What If, Guess the Damage).

        check_rows("count", [T1, T2], 2)     -> "Check: 2 purchases OK"
        check_rows("money", [T1..T4], 3700)  -> "Check: these rows add up to $37.00 OK"
    """
    return reconcile(rule, {None: list(rows)}, shown, scope)


def card_table(group: dict) -> list[dict[str, Any]]:
    """Rows for st.dataframe: Date | Merchant | Category | Amount (spending terms) | Note."""
    return [{"Date": r["date"], "Merchant": r["merchant"], "Category": r["category_text"],
             "Amount": r["display_text"], "Note": "refund" if r["type"] == "refund" else "",
             "Transaction": r["id"]} for r in group["rows"]]


def card_excluded_lines(x: dict) -> list[str]:
    """Plain sentences for the left-out rows: 'Oct 25 Transfer to Savings: transfer between your accounts'."""
    return [f"{r['date']} {r['merchant']} ({r['amount_text']}): {r['reason_text']}" for r in x["excluded"]]
