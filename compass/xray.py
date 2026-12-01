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
#   Used by:   app.py show_xray(), scripts/dump_xray_artifact.py,
#              tests/python/test_xray.py, tests/python/test_xray_app.py

from __future__ import annotations

import sqlite3
from collections import Counter
from datetime import date
from typing import Any

from compass import evidence, overview, tools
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
    activity = sorted(date.fromisoformat(r["posted_date"]) for r in included)
    start, end = period.start, period.end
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
