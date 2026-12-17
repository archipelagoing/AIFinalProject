# compass/insights.py
#
# Ticket CMP-1119-D2-01 (Gate 3, Wrapped Alpha): insight ranking and deduplication.
# Acceptance: "No repeated same-merchant cards or unsupported claims."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/insights.py (NEW file)
#   Uses:      compass/analytics.py  -> ledger() / LedgerRow (shared Week 2 helper, added with this ticket)
#              compass/money.py      -> pct_change, format_cents, spending_cents, SPENDING_KINDS (ticket 1)
#              compass/periods.py    -> previous_month, month_bounds, period_status, status_warnings (ticket 6)
#              compass/evidence.py   -> coverage_for, data_version, canonical_json (ticket 3)
#              compass/db.py         -> the insights and evidence tables (ticket 2)
#   Unblocks:  ticket 12 (awards reuse the overlap rule), ticket 13 (ranking golden tests),
#              ticket 15 (X-Ray on each card), Gate 5 ablation (CMP-1126-D2-03).
#
# THE PIPELINE (one call: wrapped_insights(con, date(2026, 10, 1)))
#   1. build_candidates  one total, one per category, one per merchant: previous month -> current month
#   2. eligibility       drop < MIN_EVIDENCE transactions, or no baseline (pct is None); record why
#   3. score             min-max normalise |delta|, |pct|, evidence count; 0.5*d + 0.3*p + 0.2*e
#   4. order             score desc, then kind, then entity (explicit tie-breaks, never input order)
#   5. diversity         skip a candidate whose evidence overlaps a picked card by >= 50%; cap 5
#   6. save_insights     one insights row per card + one evidence row per transaction
#
# WORKED EXAMPLE (synthetic_oct.json + synthetic_sep.json, September -> October)
#   Total     8550 -> 3700   7 rows   0.802  card 1  "Total spending fell 56.7% to $37.00"
#   Coffee     550 -> 1200   3 rows   0.317  card 2  "Coffee spending rose 118.2% to $12.00"
#   Starbucks  550 -> 1200   3 rows   0.317  dropped: duplicate (same 3 rows as Coffee)
#   Shopping  2000 -> 2500   3 rows   0.000  card 3  "Shopping spending rose 25.0% to $25.00"
#   Amazon    2000 -> 2500   3 rows   0.000  dropped: duplicate (same 3 rows as Shopping)
#   Groceries 6000 -> 0      1 row      -    dropped: fewer than 3 transactions
#   Trader Joe's 6000 -> 0   1 row      -    dropped: fewer than 3 transactions
#
# RULES THAT MUST NOT CHANGE
#   * Money stays in integer cents; scores and overlaps are Decimal. No floats (test_no_floats.py).
#   * Card text is built from the candidate's own cents and Decimal pct. The model never writes a number.
#   * A missing month is never treated as $0: if either month is missing, no "change" cards are made.
#   * Transaction source data is never changed. Only insights and evidence rows are written.

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Sequence

from compass.analytics import LedgerRow, ledger
from compass.evidence import canonical_json, coverage_for, data_version
from compass.money import SPENDING_KINDS, format_cents, kind_of, pct_change, spending_cents
from compass.periods import month_bounds, period_status, previous_month, status_warnings
from compass.tool_contracts import DateRange

# ---------------------------------------------------------------------------
# Tunable rules (one place, so the team and the Gate 5 ablation can change them)
# ---------------------------------------------------------------------------

W_DELTA = Decimal("0.5")       # weight of the absolute change in cents
W_PCT = Decimal("0.3")         # weight of the absolute percent change
W_EVIDENCE = Decimal("0.2")    # weight of how many transactions back the insight
WEIGHTS = (W_DELTA, W_PCT, W_EVIDENCE)   # the production weights, in score() order
MIN_EVIDENCE = 3               # fewer supporting transactions than this -> not shown (ambiguity 14)
MAX_CARDS = 5                  # at most this many cards per run
DUP_OVERLAP = Decimal("0.5")   # evidence overlap (Jaccard) at or above this -> duplicate
SCORE_PLACES = Decimal("0.001")

KIND_TOTAL = "total_change"
KIND_CATEGORY = "category_change"
KIND_MERCHANT = "merchant_change"
CHANGE_KINDS = (KIND_CATEGORY, KIND_MERCHANT, KIND_TOTAL)
TOTAL_ENTITY = "All"

REASON_FEW = "fewer than {n} transactions"
REASON_NO_BASELINE = "no baseline"
REASON_DUPLICATE = "duplicate of a higher-ranked card"
REASON_MISSING = "period missing"


# ---------------------------------------------------------------------------
# Step 1: value objects
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Candidate:
    """One possible insight: how spending on `entity` moved from the previous to the current month.

        Candidate("category_change", "Coffee", 550, 1200, ("S1", "T1", "T2"))
            .delta_cents -> 650
            .pct         -> Decimal('118.2')
    before_cents / after_cents are spending as a POSITIVE number (refunds already netted).
    evidence_ids are the spending transactions behind BOTH numbers, sorted.
    """
    kind: str
    entity: str
    before_cents: int
    after_cents: int
    evidence_ids: tuple[str, ...]

    @property
    def delta_cents(self) -> int:
        return self.after_cents - self.before_cents

    @property
    def pct(self) -> Decimal | None:
        # Worked out from the cents every time, so the two can never drift apart.
        return pct_change(self.before_cents, self.after_cents)


@dataclass(frozen=True)
class Dropped:
    """A candidate that was not shown, and the reason (kept for debugging and the Gate 5 ablation)."""
    candidate: Candidate
    reason: str


@dataclass(frozen=True)
class Card:
    """A picked insight, in display order (rank 1 = first card)."""
    rank: int
    score: Decimal
    candidate: Candidate
    text: str


@dataclass(frozen=True)
class InsightRun:
    """Everything one ranking run produced."""
    prev: tuple[date, date]
    curr: tuple[date, date]
    statuses: tuple[str, str]               # period_status of (prev, curr)
    warnings: tuple[str, ...]               # e.g. ("partial_period",): travel with the cards
    candidates: tuple[Candidate, ...]
    cards: tuple[Card, ...]
    dropped: tuple[Dropped, ...]
    rules: dict = field(default_factory=dict)


def rules_used(min_evidence: int = MIN_EVIDENCE, max_cards: int = MAX_CARDS,
               dup_overlap: Decimal = DUP_OVERLAP,
               weights: tuple[Decimal, Decimal, Decimal] = WEIGHTS) -> dict:
    """The selection rules, stored with every saved insight (README: 'the rules used')."""
    return {"weights": dict(zip(("delta", "pct", "evidence"), map(str, weights))),
            "min_evidence": min_evidence, "max_cards": max_cards, "dup_overlap": str(dup_overlap)}


# ---------------------------------------------------------------------------
# Step 2: build candidates
# ---------------------------------------------------------------------------

def _spending(rows: Sequence[LedgerRow]) -> list[LedgerRow]:
    """Only expense and refund rows count as spending (transfers, income, unknown never do)."""
    return [r for r in rows if kind_of(r) in SPENDING_KINDS]


def _candidate(kind: str, entity: str, before: list[LedgerRow], after: list[LedgerRow]) -> Candidate:
    return Candidate(kind, entity, spending_cents(before), spending_cents(after),
                     tuple(sorted(r.id for r in before + after)))


def candidates_from_rows(prev_rows: Sequence[LedgerRow], curr_rows: Sequence[LedgerRow]) -> list[Candidate]:
    """Pure version of build_candidates: one total, one per category, one per merchant.

    A category seen in only one month gets 0 cents in the other (a known zero: both months
    are already checked for coverage by the caller). Sorted by (kind, entity).
    """
    before, after = _spending(prev_rows), _spending(curr_rows)
    out = [_candidate(KIND_TOTAL, TOTAL_ENTITY, before, after)]
    for kind, attr in ((KIND_CATEGORY, "category"), (KIND_MERCHANT, "merchant")):
        for name in sorted({getattr(r, attr) for r in before + after}):
            out.append(_candidate(kind, name,
                                  [r for r in before if getattr(r, attr) == name],
                                  [r for r in after if getattr(r, attr) == name]))
    return sorted(out, key=lambda c: (c.kind, c.entity))


def _has_rows(con: sqlite3.Connection, start: date, end: date) -> bool:
    return con.execute("SELECT 1 FROM transactions WHERE posted_date >= ? AND posted_date < ? LIMIT 1",
                       (start.isoformat(), end.isoformat())).fetchone() is not None


def _status(con: sqlite3.Connection, start: date, end: date) -> str:
    cov = coverage_for(con, DateRange(start=start, end=end))
    return period_status(cov.covered_start, cov.complete, _has_rows(con, start, end))


def build_candidates(con: sqlite3.Connection, prev: tuple[date, date], curr: tuple[date, date]
                     ) -> tuple[list[Candidate], tuple[str, str], tuple[str, ...]]:
    """Candidates for prev -> curr, plus both period statuses and the warnings they raise.

    If either month is 'missing', no candidates are built: a missing month is never read as $0.
    """
    statuses = (_status(con, *prev), _status(con, *curr))
    warnings = status_warnings(list(statuses))
    if "missing" in statuses:
        return [], statuses, warnings
    return candidates_from_rows(ledger(con, *prev), ledger(con, *curr)), statuses, warnings


# ---------------------------------------------------------------------------
# Steps 3-6: eligibility, score, order, diversity
# ---------------------------------------------------------------------------

def _norm(values: list[Decimal]) -> list[Decimal]:
    """Min-max scale to [0, 1]. All equal -> all 0 (no divide by zero)."""
    lo, hi = min(values), max(values)
    if hi == lo:
        return [Decimal(0)] * len(values)
    return [(v - lo) / (hi - lo) for v in values]


def overlap(a: Sequence[str], b: Sequence[str]) -> Decimal:
    """Jaccard overlap |A n B| / |A u B| as a Decimal. Two empty sets -> 0.

        overlap(("S1", "T1", "T2"), ("S1", "T1", "T2"))  -> Decimal('1')
        overlap(("S1", "T1", "T2"), 7 total rows)       -> 3/7
    """
    sa, sb = set(a), set(b)
    union = sa | sb
    if not union:
        return Decimal(0)
    return Decimal(len(sa & sb)) / Decimal(len(union))


def eligibility(cands: Sequence[Candidate], min_evidence: int = MIN_EVIDENCE
                ) -> tuple[list[Candidate], list[Dropped]]:
    """Split into (eligible, dropped). Rule A (too few rows) is checked before rule B (no baseline)."""
    ok, dropped = [], []
    for c in cands:
        if len(c.evidence_ids) < min_evidence:
            dropped.append(Dropped(c, REASON_FEW.format(n=min_evidence)))
        elif c.pct is None:
            dropped.append(Dropped(c, REASON_NO_BASELINE))
        else:
            ok.append(c)
    return ok, dropped


def score(cands: Sequence[Candidate], weights: tuple[Decimal, Decimal, Decimal] = WEIGHTS
          ) -> list[tuple[Decimal, Candidate]]:
    """0.5*|delta| + 0.3*|pct| + 0.2*evidence, each min-max normalised over `cands`, 3 decimals.

    Scores are relative to this run only: never compare a score across months.
    Other weights are for the Gate 5 ablation only.
    """
    if not cands:
        return []
    w_delta, w_pct, w_evidence = weights
    d = _norm([Decimal(abs(c.delta_cents)) for c in cands])
    p = _norm([abs(c.pct) for c in cands])
    e = _norm([Decimal(len(c.evidence_ids)) for c in cands])
    return [((w_delta * di + w_pct * pi + w_evidence * ei).quantize(SCORE_PLACES, ROUND_HALF_UP), c)
            for di, pi, ei, c in zip(d, p, e, cands)]


def order(scored: Sequence[tuple[Decimal, Candidate]]) -> list[tuple[Decimal, Candidate]]:
    """Score descending, then kind, then entity. A category beats its merchant on a tie."""
    return sorted(scored, key=lambda sc: (-sc[0], sc[1].kind, sc[1].entity))


def card_text(c: Candidate) -> str:
    """Display sentence from the candidate's own numbers.

        Total 8550 -> 3700   -> 'Total spending fell 56.7% to $37.00'
        Coffee 550 -> 1200   -> 'Coffee spending rose 118.2% to $12.00'
        Starbucks (merchant) -> 'Spending at Starbucks rose 118.2% to $12.00'
    """
    if c.kind == KIND_TOTAL:
        subject = "Total spending"
    elif c.kind == KIND_MERCHANT:
        subject = f"Spending at {c.entity}"
    else:
        subject = f"{c.entity} spending"
    pct = c.pct
    if pct is None:
        raise ValueError("card_text needs a baseline; ineligible candidates never become cards")
    if c.delta_cents == 0:
        return f"{subject} was unchanged at {format_cents(c.after_cents)}"
    verb = "rose" if c.delta_cents > 0 else "fell"
    return f"{subject} {verb} {abs(pct)}% to {format_cents(c.after_cents)}"


def rank(cands: Sequence[Candidate], min_evidence: int = MIN_EVIDENCE, max_cards: int = MAX_CARDS,
         dup_overlap: Decimal = DUP_OVERLAP, diversity: bool = True,
         weights: tuple[Decimal, Decimal, Decimal] = WEIGHTS
         ) -> tuple[list[Card], list[Dropped]]:
    """Steps 3-6. Returns (cards in display order, dropped with reasons).

    diversity=False turns the overlap rule off (for the Gate 5 ablation only).
    Candidates never reached because the cap was hit are not reported as dropped.
    """
    ok, dropped = eligibility(cands, min_evidence)
    picked: list[tuple[Decimal, Candidate]] = []
    for s, c in order(score(ok, weights)):
        if len(picked) >= max_cards:
            break
        if diversity and any(overlap(c.evidence_ids, q.evidence_ids) >= dup_overlap for _, q in picked):
            dropped.append(Dropped(c, REASON_DUPLICATE))
            continue
        picked.append((s, c))
    cards = [Card(i, s, c, card_text(c)) for i, (s, c) in enumerate(picked, start=1)]
    return cards, dropped


def wrapped_insights(con: sqlite3.Connection, month: date, **rank_options) -> InsightRun:
    """Rank insight cards for `month` (first day of month) against the month before it."""
    curr = month_bounds(month)
    prev = month_bounds(previous_month(month))
    cands, statuses, warnings = build_candidates(con, prev, curr)
    if "missing" in statuses:
        cards, dropped = [], []
    else:
        cards, dropped = rank(cands, **rank_options)
    opts = {k: v for k, v in rank_options.items() if k in ("min_evidence", "max_cards", "dup_overlap", "weights")}
    return InsightRun(prev, curr, statuses, warnings, tuple(cands), tuple(cards), tuple(dropped),
                      rules_used(**opts))


# ---------------------------------------------------------------------------
# Step 7: save
# ---------------------------------------------------------------------------

def card_payload(card: Card, run: InsightRun, version: str) -> dict:
    """The JSON stored in insights.payload_json. Decimals go in as strings, so nothing is rounded."""
    c = card.candidate
    return {
        "entity": c.entity,
        "before_cents": c.before_cents,
        "after_cents": c.after_cents,
        "delta_cents": c.delta_cents,
        "pct_change": str(c.pct),
        "score": str(card.score),
        "rank": card.rank,
        "text": card.text,
        "previous_period": {"start": run.prev[0].isoformat(), "end": run.prev[1].isoformat()},
        "warnings": list(run.warnings),
        "evidence_ids": list(c.evidence_ids),
        "data_version": version,
        "rules": run.rules,
    }


def insight_id(card: Card, run: InsightRun, version: str) -> str:
    """Deterministic id: same period + card + data -> same id.  e.g. 'ins_3f9a0c1b2d4e'"""
    key = canonical_json([run.curr[0].isoformat(), run.curr[1].isoformat(),
                          card.candidate.kind, card.candidate.entity, version])
    return "ins_" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def save_insights(con: sqlite3.Connection, run: InsightRun, created_at: str | None = None) -> list[str]:
    """Replace this period's change insights with run.cards, in one transaction. Returns the ids.

    Each card gets one evidence row per transaction (owner_type 'insight', role 'included').
    A bad transaction id fails the foreign key and nothing from this call is saved.
    """
    version = data_version(con)
    created = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    start, end = run.curr[0].isoformat(), run.curr[1].isoformat()
    marks = ",".join("?" * len(CHANGE_KINDS))
    ids = []
    with con:
        old = [r[0] for r in con.execute(
            f"SELECT id FROM insights WHERE period_start = ? AND period_end = ? AND kind IN ({marks})",
            (start, end, *CHANGE_KINDS))]
        for old_id in old:
            con.execute("DELETE FROM evidence WHERE owner_type = 'insight' AND owner_id = ?", (old_id,))
            con.execute("DELETE FROM insights WHERE id = ?", (old_id,))
        for card in run.cards:
            iid = insight_id(card, run, version)
            con.execute(
                "INSERT INTO insights(id, kind, period_start, period_end, payload_json, created_at) "
                "VALUES(?,?,?,?,?,?)",
                (iid, card.candidate.kind, start, end,
                 json.dumps(card_payload(card, run, version), sort_keys=True), created))
            con.executemany(
                "INSERT INTO evidence(owner_type, owner_id, transaction_id, role, reason) "
                "VALUES('insight', ?, ?, 'included', NULL)",
                [(iid, tid) for tid in card.candidate.evidence_ids])
            ids.append(iid)
    return ids


def run_to_json(run: InsightRun) -> dict:
    """Plain-JSON view of a run (for the PR artifact and the UI). Money in cents, Decimals as text."""
    def cand(c: Candidate) -> dict:
        return {"kind": c.kind, "entity": c.entity, "before_cents": c.before_cents,
                "after_cents": c.after_cents, "delta_cents": c.delta_cents,
                "pct_change": None if c.pct is None else str(c.pct),
                "evidence_ids": list(c.evidence_ids)}
    return {
        "previous_period": [run.prev[0].isoformat(), run.prev[1].isoformat()],
        "current_period": [run.curr[0].isoformat(), run.curr[1].isoformat()],
        "statuses": list(run.statuses),
        "warnings": list(run.warnings),
        "rules": run.rules,
        "candidates": [cand(c) for c in run.candidates],
        "cards": [{"rank": k.rank, "score": str(k.score), "text": k.text, **cand(k.candidate)}
                  for k in run.cards],
        "dropped": [{"reason": d.reason, **cand(d.candidate)} for d in run.dropped],
    }
