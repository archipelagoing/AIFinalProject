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
# TICKET 15 ADDITION (CMP-1121-D2-01, Financial X-Ray for every Wrapped card), section 8 below:
#   streak_rows, wrapped_cards, save_wrapped_cards, saved_wrapped_cards, ensure_wrapped_cards.
#   The six metric cards are SAVED with their evidence rows (insights kind 'wrapped_card'), so
#   compass/xray.explain() can rebuild every card from stored evidence. The six metrics above
#   are unchanged (ticket 13's golden tests keep passing).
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

import hashlib
import json
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Sequence

from compass.analytics import LedgerRow, ledger
from compass.evidence import canonical_json, coverage_for, data_version
from compass.money import SPENDING_KINDS, format_cents, kind_of, spending_cents
from compass.overview import month_label, month_period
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


# ---------------------------------------------------------------------------
# 8. Ticket 15 (CMP-1121-D2-01): the six metric cards, saved with their evidence
# ---------------------------------------------------------------------------
#
# Why this section exists: the X-Ray must rebuild every card from STORED evidence, never from a
# fresh query (Week 2 guide, ticket 15). Awards (ticket 12) and insights (ticket 9) were already
# saved; the six metrics above were not. Each card below is saved as one insights row
# (kind 'wrapped_card') plus one evidence row per transaction (owner_type 'insight').
#
# The evidence.reason column tags the parts of a calculation (no schema change needed):
#   previous_period / current_period   month-over-month card
#   numerator / denominator            top-category share card (a row can be in both)
#   NULL                               every other card
# Excluded rows are saved too (role 'excluded', reason = their type), so the X-Ray can say what
# was left out without asking the database a new question.
#
# The seven cards (pending confirmation from Dev 4 / product, ccl_d2t15.txt B3):
#   1 total_spent       money        2 mom_change   pct_mom     3 top_category   pct_share
#   4 top_merchant      money        5 biggest_purchase single  6 spending_streak streak
#   7 Money Awards      saved by compass/awards.save_awards (one rule per award metric)

CARD_KIND = "wrapped_card"           # insights.kind for the saved metric cards
CARD_RULES_VERSION = "wrapped-cards-v1"

CARD_KEYS = ("total_spent", "mom_change", "top_category", "top_merchant",
             "biggest_purchase", "spending_streak")
CARD_TITLES = {
    "total_spent": "Total spent",
    "mom_change": "Month-over-month change",
    "top_category": "Top category",
    "top_merchant": "Top merchant",
    "biggest_purchase": "Biggest purchase",
    "spending_streak": "Spending streak",
}
CARD_RULES = {
    "total_spent": "money",
    "mom_change": "pct_mom",
    "top_category": "pct_share",
    "top_merchant": "money",
    "biggest_purchase": "single",
    "spending_streak": "streak",
}
NOT_OFFERED_REASONS = {
    "no_spending": "no spending this month",
    "no_previous_month": "the previous month isn't fully imported",
    "no_baseline": "the previous month had no spending to compare with",
    "no_category": "no category has spending above $0",
    "no_merchant": "no merchant has spending above $0",
    "no_purchase": "no purchases this month",
    "no_streak": "no purchases this month",
}
CARDS_NOT_OFFERED_TEXT = "Wrapped cards wait for the full month: {label} isn't fully imported yet."

_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _short_date(posted_date: str) -> str:
    """'2026-10-15' -> 'Oct 15, 2026'."""
    d = date.fromisoformat(posted_date)
    return f"{_MONTH_ABBR[d.month - 1]} {d.day}, {d.year}"


def previous_month(month: str) -> str:
    """'2026-10' -> '2026-09'; '2026-01' -> '2025-12'."""
    start, _ = month_period(month)
    prev = start - timedelta(days=1)
    return f"{prev.year:04d}-{prev.month:02d}"


def streak_rows(rows: Sequence[LedgerRow]) -> list[LedgerRow]:
    """The expense rows of the longest run of consecutive days (ties -> the EARLIEST run).

        October (Oct 3, 10, 15)      -> [T1]               (3 runs of 1 day, Oct 3 is first)
        Nov 1, 2, 3 and 5            -> the Nov 1-3 rows   (3 days)
        two expenses on Nov 1        -> both rows of Nov 1 are part of the run
    len({r.posted_date for r in streak_rows(rows)}) == longest_streak(rows), always.
    """
    expenses = [r for r in _ordered(rows) if kind_of(r) == "expense"]
    days = sorted({date.fromisoformat(r.posted_date) for r in expenses})
    best_start = best_len = 0
    run_start = 0
    for i in range(len(days)):
        if i > 0 and days[i] - days[i - 1] != timedelta(days=1):
            run_start = i
        if i - run_start + 1 > best_len:          # strictly longer: an earlier run wins a tie
            best_start, best_len = run_start, i - run_start + 1
    chosen = {d.isoformat() for d in days[best_start:best_start + best_len]}
    return [r for r in expenses if r.posted_date in chosen]


def _ev(rows: Sequence[LedgerRow], reason: str | None = None) -> list[list]:
    return [[r.id, "included", reason] for r in rows]


def _excluded(rows: Sequence[LedgerRow]) -> list[list]:
    """Rows that are not spending, with their type as the reason (transfer / income / unknown)."""
    return [[r.id, "excluded", kind_of(r)] for r in _ordered(rows) if kind_of(r) not in SPENDING_KINDS]


def _card(key: str, headline, headline_text: str, sentence: str, evidence: list[list],
          scope: dict | None = None, extra: dict | None = None) -> dict:
    out = {"key": key, "title": CARD_TITLES[key], "rule": CARD_RULES[key],
           "headline": headline, "headline_text": headline_text, "sentence": sentence,
           "scope": dict(scope or {}), "evidence": evidence}
    out.update(extra or {})
    return out


def wrapped_cards(rows: Sequence[LedgerRow], status: str, month: str,
                  prev_rows: Sequence[LedgerRow] = (), prev_status: str = "missing") -> dict:
    """The six metric cards for one month, each with the evidence that proves it. Pure function.

    Returns {"status": "ok" | "not_offered", "cards": [...], "not_offered": [{"key", "reason"}]}.
    Only a FULL month gets cards (like awards). Worked example, October (+ September):
        total_spent       $37.00            T1-T4                         excluded T5, T6
        mom_change        -56.7%            S1-S3 previous, T1-T4 current excluded S4, T5, T6
        top_category      Shopping 67.6%    numerator T3, T4; denominator T1-T4
        top_merchant      Amazon $25.00     T3, T4
        biggest_purchase  Amazon $40.00     T3
        spending_streak   1 day             T1
    Every number comes from the metric functions above (one formula each in the repo).
    """
    label = month_label(month)
    if status != "full":
        return {"status": "not_offered", "month": month, "label": label, "cards": [],
                "not_offered": [], "text": CARDS_NOT_OFFERED_TEXT.format(label=label)}
    spend = _spending_rows(rows)
    excluded = _excluded(rows)
    cards: list[dict] = []
    skipped: list[dict] = []

    # 1. Total spent (money)
    total = spending_total(rows)
    if spend:
        cards.append(_card("total_spent", total, format_cents(total),
                           f"{format_cents(total)} spent in {label}", _ev(spend) + excluded))
    else:
        skipped.append({"key": "total_spent", "reason": "no_spending"})

    # 2. Month-over-month change (percentage from two labelled row sets)
    prev = previous_month(month)
    prev_label = month_label(prev)
    mom = mom_change(prev_rows, rows, prev_status, status)
    if prev_status != "full":
        skipped.append({"key": "mom_change", "reason": "no_previous_month"})
    elif mom["pct"] is None:
        skipped.append({"key": "mom_change", "reason": "no_baseline"})
    else:
        cards.append(_card("mom_change", mom["pct"], f"{mom['pct']}%",
                           f"{label} vs {prev_label}: {mom['pct']}%",
                           _ev(_spending_rows(prev_rows), "previous_period")
                           + _ev(spend, "current_period") + _excluded(prev_rows) + excluded,
                           extra={"prev_month": prev, "prev_label": prev_label,
                                  "prev_cents": mom["prev_cents"], "curr_cents": mom["curr_cents"]}))

    # 3. Top category with its share (percentage from numerator / denominator rows)
    nets = category_nets(rows)
    shares = category_shares(rows)
    positive = {c: v for c, v in nets.items() if v > 0}
    if positive:
        top = min(positive, key=lambda c: (-positive[c], c))     # highest net, name A-Z on ties
        num = [r for r in spend if r.category == top]
        den = [r for r in spend if r.category in positive]       # same denominator as category_shares
        cards.append(_card("top_category", shares[top], f"{top} - {shares[top]}% of your spending",
                           f"{top}: {shares[top]}% of your spending in {label}",
                           _ev(num, "numerator") + _ev(den, "denominator") + excluded,
                           scope={"category": top}))
    else:
        skipped.append({"key": "top_category", "reason": "no_category"})

    # 4. Top merchant (money, one merchant)
    ranked = top_merchants(rows, n=1)
    if ranked:
        m = ranked[0]
        ids = set(m["evidence_ids"])
        cards.append(_card("top_merchant", m["net_cents"], f"{m['merchant']} - {format_cents(m['net_cents'])}",
                           f"{m['merchant']}: {format_cents(m['net_cents'])} in {label}",
                           _ev([r for r in spend if r.id in ids]), scope={"merchant": m["merchant"]}))
    else:
        skipped.append({"key": "top_merchant", "reason": "no_merchant"})

    # 5. Biggest purchase (single row) - the same rule as the Big Ticket award (ticket 12)
    expenses = [r for r in _ordered(rows) if kind_of(r) == "expense"]
    if expenses:
        top_row = min(expenses, key=lambda r: (r.amount_cents, r.posted_date, r.id))
        cents = -top_row.amount_cents
        cards.append(_card("biggest_purchase", cents,
                           f"{top_row.merchant} - {format_cents(cents)}",
                           f"{format_cents(cents)} at {top_row.merchant} on {_short_date(top_row.posted_date)}",
                           _ev([top_row]), scope={"merchant": top_row.merchant}))
    else:
        skipped.append({"key": "biggest_purchase", "reason": "no_purchase"})

    # 6. Spending streak (consecutive days)
    days = longest_streak(rows)
    if days:
        run = streak_rows(rows)
        word = "day" if days == 1 else "days"
        cards.append(_card("spending_streak", days, f"{days} {word} in a row",
                           f"Longest run of days with a purchase in {label}: {days} {word}",
                           _ev(run)))
    else:
        skipped.append({"key": "spending_streak", "reason": "no_streak"})

    for position, card in enumerate(cards, start=1):
        card["position"] = position
        card["month"] = month
    return {"status": "ok", "month": month, "label": label, "cards": cards, "not_offered": skipped,
            "text": ""}


def cards_for_month(con: sqlite3.Connection, month: str) -> dict:
    """wrapped_cards for one month of the database, with the previous month for the MoM card."""
    rows, status = month_rows(con, month)
    prev_rows, prev_status = month_rows(con, previous_month(month))
    return wrapped_cards(rows, status, month, prev_rows, prev_status)


def card_id(month: str, key: str, version: str) -> str:
    """Deterministic id: same month + card + rules + data -> same id. e.g. 'wcd_1a2b3c4d5e6f'"""
    text = canonical_json([month, key, CARD_RULES_VERSION, version])
    return "wcd_" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def save_wrapped_cards(con: sqlite3.Connection, month: str, created_at: str | None = None) -> list[str]:
    """Replace this month's saved metric cards, in one transaction. Returns the new ids.

    Only insights rows with kind 'wrapped_card' are replaced, so awards and ticket 9's insight
    cards for the month are kept. A month that isn't offered deletes the old cards and saves none
    (an out-of-date card must never outlive its data). A bad transaction id fails the foreign key
    and nothing from this call is saved.
    """
    run = cards_for_month(con, month)
    version = data_version(con)
    created = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    start, end = month_period(month)
    ids: list[str] = []
    with con:
        old = [r[0] for r in con.execute(
            "SELECT id FROM insights WHERE period_start = ? AND period_end = ? AND kind = ?",
            (start.isoformat(), end.isoformat(), CARD_KIND))]
        for old_id in old:
            con.execute("DELETE FROM evidence WHERE owner_type = 'insight' AND owner_id = ?", (old_id,))
            con.execute("DELETE FROM insights WHERE id = ?", (old_id,))
        for card in run["cards"]:
            cid = card_id(month, card["key"], version)
            payload = {k: v for k, v in card.items() if k != "evidence"}
            payload.update(rules_version=CARD_RULES_VERSION, data_version=version,
                           evidence_ids=[e[0] for e in card["evidence"] if e[1] == "included"])
            con.execute(
                "INSERT INTO insights(id, kind, period_start, period_end, payload_json, created_at) "
                "VALUES(?,?,?,?,?,?)",
                (cid, CARD_KIND, start.isoformat(), end.isoformat(),
                 json.dumps(payload, sort_keys=True), created))
            con.executemany(
                "INSERT INTO evidence(owner_type, owner_id, transaction_id, role, reason) "
                "VALUES('insight', ?, ?, ?, ?)",
                [(cid, tid, role, reason) for tid, role, reason in card["evidence"]])
            ids.append(cid)
    return ids


def saved_wrapped_cards(con: sqlite3.Connection, month: str) -> list[dict]:
    """The saved card payloads for a month, in card order (each with its id)."""
    start, end = month_period(month)
    out = [{"id": cid, **json.loads(payload)} for cid, payload in con.execute(
        "SELECT id, payload_json FROM insights WHERE kind = ? AND period_start = ? AND period_end = ?",
        (CARD_KIND, start.isoformat(), end.isoformat()))]
    return sorted(out, key=lambda p: p["position"])


def ensure_wrapped_cards(con: sqlite3.Connection, month: str) -> list[dict]:
    """Saved cards for the month; saves them first only if NONE are saved yet.

    Cards that already exist are never silently re-made: if the data changed since, the X-Ray
    marks them stale and the user regenerates them on purpose (Week 2 guide: "The card is
    hidden until it's regenerated").
    """
    saved = saved_wrapped_cards(con, month)
    if not saved:
        save_wrapped_cards(con, month)
        saved = saved_wrapped_cards(con, month)
    return saved
