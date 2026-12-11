# compass/awards.py
#
# Ticket CMP-1119-D2-04 (Gate 3, Wrapped Alpha): Money Awards generator.
# Scope: "Implement deterministic award selection and award card UI."
# Acceptance: "Award supported by named metrics and evidence."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/awards.py (NEW file)
#   Uses:      compass/analytics.py  -> ledger() / LedgerRow (shared Week 2 helper, ticket 9)
#              compass/money.py      -> kind_of, format_cents, SPENDING_KINDS (ticket 1)
#              compass/insights.py   -> overlap() and DUP_OVERLAP: the same 50% Jaccard rule (ticket 9)
#              compass/overview.py   -> month_period, month_label (ticket 5)
#              compass/periods.py    -> period_status (ticket 6)
#              compass/evidence.py   -> coverage_for, data_version, canonical_json (ticket 3)
#              compass/db.py         -> the insights and evidence tables (ticket 2)
#   Used by:   app.py -> show_awards (award cards under the overview)
#              ticket 15: award_from_payload(); app.py now shows SAVED awards with an X-Ray
#   Unblocks:  ticket 13 (award golden tests in the Wrapped suite), ticket 15 (X-Ray on award
#              cards), Gate 5 scenario/award bug fixes (CMP-1126-D2-04).
#
# THE FOUR AWARDS (tried in this order; each has one rule, one metric and one tie-break)
#   Most Loyal     merchant with the most expense rows   visit_count            >= 2 visits    higher gross spend, then name A-Z
#   Big Ticket     largest single expense                largest_expense_cents  >= 1 expense   earlier date, then id
#   Refund Hero    merchant with the most refunded cents refund_cents           >= 1 refund    name A-Z
#   Category King  category with the highest net spend   net_spend_cents        net > $0       name A-Z
#
# DIVERSITY (same as ticket 9)
#   * at most one award per merchant (Category King's winner is a category, so only the next rule
#     applies to it);
#   * an award whose evidence overlaps an already PICKED award by 50% or more (Jaccard) is skipped.
#
# WORKED EXAMPLE (synthetic_oct.json, October 2026)
#   Most Loyal     Starbucks  visit_count = 2              T1, T2   awarded
#   Big Ticket     Amazon     largest_expense_cents = 4000 T3       awarded
#   Refund Hero    Amazon     refund_cents = 1500          T4       skipped: Amazon already has an award
#   Category King  Shopping   net_spend_cents = 2500       T3, T4   skipped: 50% evidence overlap with Big Ticket
# September (synthetic_sep.json): only Big Ticket (Trader Joe's, $60.00, S3); Category King
# (Groceries, S3) is skipped for 100% overlap; Most Loyal and Refund Hero are not eligible.
#
# RULES THAT MUST NOT CHANGE
#   * Money stays in integer cents; overlaps are Decimal. No floats (test_no_floats.py).
#   * Award text is built from the metric value and the evidence rows, never from a model.
#   * Skipping an award is fine; inventing a weak one isn't ("Most Loyal: 1 visit" never appears).
#   * Only a FULL month gets awards; a missing month is never read as "no spending".
#   * Transaction source data is never changed. Only insights (kind 'award') and evidence rows are written.

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable, Sequence

from compass.analytics import LedgerRow, ledger
from compass.evidence import canonical_json, coverage_for, data_version
from compass.insights import DUP_OVERLAP, overlap
from compass.money import SPENDING_KINDS, format_cents, kind_of
from compass.overview import month_label, month_period
from compass.periods import period_status
from compass.tool_contracts import DateRange

# ---------------------------------------------------------------------------
# Rules in one place
# ---------------------------------------------------------------------------

AWARD_KIND = "award"            # insights.kind for saved awards (ticket 9 uses the change kinds)
RULES_VERSION = "awards-v1"     # bump when a rule changes, so saved award ids change too
MIN_VISITS = 2                  # Most Loyal needs at least this many expense rows

MOST_LOYAL = "Most Loyal"
BIG_TICKET = "Big Ticket"
REFUND_HERO = "Refund Hero"
CATEGORY_KING = "Category King"

WINNER_MERCHANT = "merchant"
WINNER_CATEGORY = "category"

METRIC_VISITS = "visit_count"
METRIC_LARGEST = "largest_expense_cents"
METRIC_REFUND = "refund_cents"
METRIC_NET = "net_spend_cents"

REASON_SAME_MERCHANT = "{winner} already has an award"
REASON_OVERLAP = "{pct}% evidence overlap with {other}"

STATUS_OK = "ok"
STATUS_NOT_OFFERED = "not_offered"
_STATUS_REASON = {"missing": "no_data", "partial": "partial_month", "unknown": "no_coverage"}
NOT_OFFERED_TEXT = {
    "no_data": "There's no imported data for {label}, so there are no awards.",
    "partial_month": "{label} isn't complete in your imported statements yet, so awards wait for the full month.",
    "no_coverage": "We can't tell whether {label} is complete in your statements, so no awards are given.",
}
NO_AWARDS_TEXT = "No awards in {label}: nothing met an award rule."

_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass(frozen=True)
class Award:
    """One award. value is always a non-negative whole number (cents, or a count for visits).

        Award("Most Loyal", "Starbucks", "merchant", "visit_count", 2, ("T1", "T2"))
    """
    name: str
    winner: str
    winner_kind: str            # "merchant" | "category"
    metric: str
    value: int
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class Skipped:
    award: Award
    reason: str


@dataclass(frozen=True)
class AwardRun:
    """The result of one awards pass over one month."""
    status: str                          # "ok" | "not_offered"
    reason: str | None                   # why not offered (no_data / partial_month / no_coverage)
    month: str | None                    # '2026-10'
    label: str                           # 'October 2026'
    period: tuple[date, date] | None     # half-open [start, end)
    picked: tuple[Award, ...]
    skipped: tuple[Skipped, ...]
    not_eligible: tuple[str, ...]
    rows: tuple[LedgerRow, ...]          # the month's ledger, so cards can show their sources


# ---------------------------------------------------------------------------
# Step 1: one small function per award (None when the eligibility rule isn't met)
# ---------------------------------------------------------------------------

AwardFn = Callable[[Sequence[LedgerRow]], "Award | None"]


def _award(name: str) -> Callable[[AwardFn], AwardFn]:
    """Tag an award function with its display name, so pick_awards can report 'not eligible'."""
    def tag(fn: AwardFn) -> AwardFn:
        fn.award_name = name  # type: ignore[attr-defined]
        return fn
    return tag


def _ordered(rows: Sequence[LedgerRow]) -> list[LedgerRow]:
    """Ledger order (posted_date, id): evidence lists never depend on input order."""
    return sorted(rows, key=lambda r: (r.posted_date, r.id))


def _group(rows: Sequence[LedgerRow], attr: str, kinds: Sequence[str]) -> dict[str, list[LedgerRow]]:
    groups: dict[str, list[LedgerRow]] = defaultdict(list)
    for r in _ordered(rows):
        if kind_of(r) in kinds:
            groups[getattr(r, attr)].append(r)
    return groups


@_award(MOST_LOYAL)
def most_loyal(rows: Sequence[LedgerRow]) -> Award | None:
    """Merchant with the most expense rows; ties -> higher gross spend, then name A-Z.

        October: Starbucks has T1 + T2 -> Award("Most Loyal", "Starbucks", ..., 2, ("T1", "T2"))
        September: every merchant has 1 visit -> None
    """
    visits = _group(rows, "merchant", ("expense",))
    if not visits:
        return None
    # Expense amounts are negative, so a SMALLER sum means a HIGHER gross spend.
    winner = min(visits, key=lambda m: (-len(visits[m]), sum(r.amount_cents for r in visits[m]), m))
    txns = visits[winner]
    if len(txns) < MIN_VISITS:
        return None
    return Award(MOST_LOYAL, winner, WINNER_MERCHANT, METRIC_VISITS, len(txns), tuple(r.id for r in txns))


@_award(BIG_TICKET)
def big_ticket(rows: Sequence[LedgerRow]) -> Award | None:
    """Largest single expense; ties -> earlier date, then id.

    Expenses are negative, so the largest expense is the MINIMUM amount_cents (never max).
        October: T3 Amazon -4000 -> Award("Big Ticket", "Amazon", ..., 4000, ("T3",))
    """
    expenses = [r for r in rows if kind_of(r) == "expense"]
    if not expenses:
        return None
    top = min(expenses, key=lambda r: (r.amount_cents, r.posted_date, r.id))
    return Award(BIG_TICKET, top.merchant, WINNER_MERCHANT, METRIC_LARGEST, -top.amount_cents, (top.id,))


@_award(REFUND_HERO)
def refund_hero(rows: Sequence[LedgerRow]) -> Award | None:
    """Merchant with the most refunded cents; ties -> name A-Z.

        October: Amazon T4 +1500 -> Award("Refund Hero", "Amazon", ..., 1500, ("T4",))
    """
    refunds = _group(rows, "merchant", ("refund",))
    if not refunds:
        return None
    winner = min(refunds, key=lambda m: (-sum(r.amount_cents for r in refunds[m]), m))
    txns = refunds[winner]
    total = sum(r.amount_cents for r in txns)
    if total <= 0:
        return None
    return Award(REFUND_HERO, winner, WINNER_MERCHANT, METRIC_REFUND, total, tuple(r.id for r in txns))


@_award(CATEGORY_KING)
def category_king(rows: Sequence[LedgerRow]) -> Award | None:
    """Category with the highest net spending (expenses minus refunds); ties -> name A-Z.

    Eligible only if that net spending is above $0, so a net-refund category never wins.
        October: Shopping = -(-4000 + 1500) = 2500 -> Award("Category King", "Shopping", ..., ("T3", "T4"))
    """
    cats = _group(rows, "category", SPENDING_KINDS)
    if not cats:
        return None
    net = {c: -sum(r.amount_cents for r in txns) for c, txns in cats.items()}
    winner = min(net, key=lambda c: (-net[c], c))
    if net[winner] <= 0:
        return None
    return Award(CATEGORY_KING, winner, WINNER_CATEGORY, METRIC_NET, net[winner],
                 tuple(r.id for r in cats[winner]))


AWARDS: tuple[AwardFn, ...] = (most_loyal, big_ticket, refund_hero, category_king)  # tried in this order


# ---------------------------------------------------------------------------
# Step 2: pick awards in order, apply the diversity rules, record what was skipped and why
# ---------------------------------------------------------------------------

def _pct_text(share: Decimal) -> str:
    """Decimal('0.5') -> '50'; Decimal('2') / 3 -> '67'."""
    return str((share * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def pick_awards(rows: Sequence[LedgerRow], awards: Sequence[AwardFn] = AWARDS,
                dup_overlap: Decimal = DUP_OVERLAP
                ) -> tuple[tuple[Award, ...], tuple[Skipped, ...], tuple[str, ...]]:
    """(picked, skipped, not_eligible) for one month's rows. Pure and deterministic.

        October -> picked (Most Loyal, Big Ticket);
                   skipped (Refund Hero: 'Amazon already has an award',
                            Category King: '50% evidence overlap with Big Ticket'); not_eligible ()
    """
    picked: list[Award] = []
    skipped: list[Skipped] = []
    not_eligible: list[str] = []
    for fn in awards:
        award = fn(rows)
        if award is None:
            not_eligible.append(fn.award_name)  # type: ignore[attr-defined]
            continue
        if award.winner_kind == WINNER_MERCHANT and any(
                p.winner_kind == WINNER_MERCHANT and p.winner == award.winner for p in picked):
            skipped.append(Skipped(award, REASON_SAME_MERCHANT.format(winner=award.winner)))
            continue
        clash = next((p for p in picked if overlap(award.evidence_ids, p.evidence_ids) >= dup_overlap), None)
        if clash is not None:
            share = overlap(award.evidence_ids, clash.evidence_ids)
            skipped.append(Skipped(award, REASON_OVERLAP.format(pct=_pct_text(share), other=clash.name)))
            continue
        picked.append(award)
    return tuple(picked), tuple(skipped), tuple(not_eligible)


def awards_from_rows(rows: Sequence[LedgerRow], status: str, month: str | None = None) -> AwardRun:
    """pick_awards for one month, gated on its coverage status. Pure function.

    status: periods.period_status(...) -> "full" | "partial" | "unknown" | "missing".
    Only "full" months get awards; the others return status "not_offered" with a reason.
    """
    label = month_label(month) if month else "this month"
    period = month_period(month) if month else None
    if status != "full":
        return AwardRun(STATUS_NOT_OFFERED, _STATUS_REASON.get(status, "no_coverage"), month, label,
                        period, (), (), (), tuple(_ordered(rows)))
    picked, skipped, not_eligible = pick_awards(rows)
    return AwardRun(STATUS_OK, None, month, label, period, picked, skipped, not_eligible,
                    tuple(_ordered(rows)))


def awards_for_month(con: sqlite3.Connection, month: str) -> AwardRun:
    """Awards for one month of the database ('2026-10'), corrections applied through ledger()."""
    start, end = month_period(month)
    rows = ledger(con, start, end)
    cov = coverage_for(con, DateRange(start=start, end=end))
    status = period_status(cov.covered_start, cov.complete, bool(rows))
    return awards_from_rows(rows, status, month)


# ---------------------------------------------------------------------------
# Step 3: card text, built only from the metric value and the evidence rows
# ---------------------------------------------------------------------------

def _date_text(posted_date: str) -> str:
    """'2026-10-15' -> 'Oct 15, 2026' (no locale, no strftime)."""
    d = date.fromisoformat(posted_date)
    return f"{_MONTH_ABBR[d.month - 1]} {d.day}, {d.year}"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def value_text(award: Award) -> str:
    """The headline number alone: '2 visits', '$40.00'."""
    if award.metric == METRIC_VISITS:
        return _plural(award.value, "visit")
    if award.metric in (METRIC_LARGEST, METRIC_REFUND, METRIC_NET):
        return format_cents(award.value)
    raise ValueError(f"unknown award metric: {award.metric}")


def award_sentence(award: Award, label: str, rows: Sequence[LedgerRow]) -> str:
    """The card's sentence.

        Most Loyal    -> '2 visits in October 2026'
        Big Ticket    -> '$40.00 on Oct 15, 2026'
        Refund Hero   -> '$15.00 refunded in October 2026'
        Category King -> '$25.00 net spending in October 2026'
    """
    amount = value_text(award)
    if award.metric == METRIC_VISITS:
        return f"{amount} in {label}"
    if award.metric == METRIC_LARGEST:
        by_id = {r.id: r for r in rows}
        return f"{amount} on {_date_text(by_id[award.evidence_ids[0]].posted_date)}"
    if award.metric == METRIC_REFUND:
        return f"{amount} refunded in {label}"
    return f"{amount} net spending in {label}"   # METRIC_NET (value_text already rejected unknowns)


def value_from_evidence(award: Award, rows: Sequence[LedgerRow]) -> int:
    """Recompute the award's value from its evidence rows alone (the reconciliation check).

    Raises KeyError if an evidence id isn't among rows.
    """
    by_id = {r.id: r for r in rows}
    ev = [by_id[i] for i in award.evidence_ids]
    if award.metric == METRIC_VISITS:
        return len(ev)
    if award.metric == METRIC_LARGEST:
        return -ev[0].amount_cents
    if award.metric == METRIC_REFUND:
        return sum(r.amount_cents for r in ev)
    if award.metric == METRIC_NET:
        return -sum(r.amount_cents for r in ev)
    raise ValueError(f"unknown award metric: {award.metric}")


def sources_text(award: Award, rows: Sequence[LedgerRow]) -> str:
    """Line under the sources table that proves the headline from the rows."""
    n = len(award.evidence_ids)
    if award.metric == METRIC_VISITS:
        return f"{_plural(n, 'purchase')} at {award.winner} in this month."
    if award.metric == METRIC_LARGEST:
        return f"The single largest purchase this month: {format_cents(value_from_evidence(award, rows))}."
    if award.metric == METRIC_REFUND:
        return f"These {_plural(n, 'refund')} add up to {format_cents(value_from_evidence(award, rows))}."
    return (f"These rows add up to {format_cents(value_from_evidence(award, rows))} "
            "(purchases minus refunds).")


def source_rows(award: Award, rows: Sequence[LedgerRow]) -> list[dict]:
    """Table rows for the card's 'Show sources' expander (formatted text only)."""
    by_id = {r.id: r for r in rows}
    out = []
    for i in award.evidence_ids:
        r = by_id[i]
        out.append({"Date": r.posted_date, "Merchant": r.merchant, "Category": r.category,
                    "Type": kind_of(r), "Amount": format_cents(r.amount_cents), "ID": r.id})
    return out


def award_from_payload(payload: dict) -> Award:
    """A saved award payload back into an Award (ticket 15: the X-Ray shows saved awards).

        {"name": "Most Loyal", "winner": "Starbucks", ..., "evidence_ids": ["T1", "T2"]}
            -> Award("Most Loyal", "Starbucks", "merchant", "visit_count", 2, ("T1", "T2"))
    """
    return Award(payload["name"], payload["winner"], payload["winner_kind"], payload["metric"],
                 payload["value"], tuple(payload["evidence_ids"]))


def card_payload(award: Award, run: AwardRun, position: int, version: str) -> dict:
    """The JSON stored in insights.payload_json and shown on the card. Ints and text only."""
    return {
        "position": position,
        "name": award.name,
        "title": f"Award: {award.name}",
        "winner": award.winner,
        "winner_kind": award.winner_kind,
        "metric": award.metric,
        "value": award.value,
        "value_text": value_text(award),
        "sentence": award_sentence(award, run.label, run.rows),
        "evidence_ids": list(award.evidence_ids),
        "month": run.month,
        "rules_version": RULES_VERSION,
        "data_version": version,
    }


def cards(run: AwardRun, version: str = "") -> list[dict]:
    """Every picked award as a card payload, in AWARDS order."""
    return [card_payload(a, run, i, version) for i, a in enumerate(run.picked, start=1)]


def not_offered_text(run: AwardRun) -> str:
    return NOT_OFFERED_TEXT[run.reason or "no_coverage"].format(label=run.label)


def no_awards_text(run: AwardRun) -> str:
    return NO_AWARDS_TEXT.format(label=run.label)


# ---------------------------------------------------------------------------
# Step 4: save the picked awards with their evidence
# ---------------------------------------------------------------------------

def award_id(award: Award, run: AwardRun, version: str) -> str:
    """Deterministic id: same month + award + rules + data -> same id.  e.g. 'awd_1a2b3c4d5e6f'"""
    if run.period is None:
        raise ValueError("an award run needs a month to be saved")
    key = canonical_json([run.period[0].isoformat(), run.period[1].isoformat(), award.name,
                          RULES_VERSION, version])
    return "awd_" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def save_awards(con: sqlite3.Connection, run: AwardRun, created_at: str | None = None) -> list[str]:
    """Replace this month's awards with run.picked, in one transaction. Returns the new ids.

    Only rows with kind 'award' are replaced, so ticket 9's insight cards for the month are kept.
    Each award gets one evidence row per transaction (owner_type 'insight', role 'included').
    A bad transaction id fails the foreign key and nothing from this call is saved.
    A run that isn't offered (missing/partial month) changes nothing and returns [].
    """
    if run.status != STATUS_OK:
        return []
    if run.period is None:
        raise ValueError("an award run needs a month to be saved")
    version = data_version(con)
    created = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    start, end = run.period[0].isoformat(), run.period[1].isoformat()
    ids: list[str] = []
    with con:
        old = [r[0] for r in con.execute(
            "SELECT id FROM insights WHERE period_start = ? AND period_end = ? AND kind = ?",
            (start, end, AWARD_KIND))]
        for old_id in old:
            con.execute("DELETE FROM evidence WHERE owner_type = 'insight' AND owner_id = ?", (old_id,))
            con.execute("DELETE FROM insights WHERE id = ?", (old_id,))
        for position, award in enumerate(run.picked, start=1):
            aid = award_id(award, run, version)
            con.execute(
                "INSERT INTO insights(id, kind, period_start, period_end, payload_json, created_at) "
                "VALUES(?,?,?,?,?,?)",
                (aid, AWARD_KIND, start, end,
                 json.dumps(card_payload(award, run, position, version), sort_keys=True), created))
            con.executemany(
                "INSERT INTO evidence(owner_type, owner_id, transaction_id, role, reason) "
                "VALUES('insight', ?, ?, 'included', NULL)",
                [(aid, tid) for tid in award.evidence_ids])
            ids.append(aid)
    return ids


def saved_awards(con: sqlite3.Connection, month: str) -> list[dict]:
    """The saved award payloads for a month, in AWARDS order (each with its id)."""
    start, end = month_period(month)
    out = []
    for aid, payload in con.execute(
            "SELECT id, payload_json FROM insights WHERE kind = ? AND period_start = ? AND period_end = ?",
            (AWARD_KIND, start.isoformat(), end.isoformat())):
        out.append({"id": aid, **json.loads(payload)})
    return sorted(out, key=lambda p: p["position"])


# ---------------------------------------------------------------------------
# JSON view of a run (dump script, PR artifact, later tool traces)
# ---------------------------------------------------------------------------

def award_to_json(award: Award) -> dict:
    return {"name": award.name, "winner": award.winner, "winner_kind": award.winner_kind,
            "metric": award.metric, "value": award.value, "evidence_ids": list(award.evidence_ids)}


def run_to_json(run: AwardRun) -> dict:
    return {
        "status": run.status,
        "reason": run.reason,
        "month": run.month,
        "label": run.label,
        "period": None if run.period is None else
        {"start": run.period[0].isoformat(), "end": run.period[1].isoformat()},
        "picked": [award_to_json(a) for a in run.picked],
        "skipped": [{**award_to_json(s.award), "reason": s.reason} for s in run.skipped],
        "not_eligible": list(run.not_eligible),
        "cards": [{k: v for k, v in c.items() if k != "data_version"} for c in cards(run)],
        "rules": {"version": RULES_VERSION, "min_visits": MIN_VISITS, "dup_overlap": str(DUP_OVERLAP),
                  "order": [fn.award_name for fn in AWARDS]},  # type: ignore[attr-defined]
    }
