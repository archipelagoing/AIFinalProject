# tests/python/test_insights.py
#
# Ticket CMP-1119-D2-01 (Gate 3): insight ranking and deduplication.
# Acceptance covered here: "No repeated same-merchant cards or unsupported claims."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_insights.py (NEW file)
#   Tests:     compass/insights.py (candidates, eligibility, score, order, diversity, save)
#              compass/analytics.py (ledger / LedgerRow, the shared Week 2 helper)
#   Uses:      tests/python/fixtures/golden_insights.json -> expected outputs (worked by hand)
#              tests/python/fixtures/synthetic_sep.json   -> S1-S4, the September month
#              compass/seed_synthetic.py + synthetic_oct.json -> T1-T7 (ticket 2)
#   Same setup style as test_compare_periods.py: one fresh temporary database per test.
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_insights.py

import json
import random
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from compass.analytics import LedgerRow, ledger
from compass.db import connect, correct_classification
from compass.insights import (
    DUP_OVERLAP,
    REASON_DUPLICATE,
    REASON_NO_BASELINE,
    Candidate,
    candidates_from_rows,
    card_text,
    eligibility,
    order,
    overlap,
    rank,
    run_to_json,
    save_insights,
    score,
    wrapped_insights,
)
from compass.seed_synthetic import load_fixture, seed

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOLDEN = json.loads((FIXTURES / "golden_insights.json").read_text(encoding="utf-8"))
SEP_FIXTURE = FIXTURES / "synthetic_sep.json"
OCT = date(2026, 10, 1)
NOW = "2026-12-02T00:00:00+00:00"


@pytest.fixture
def con(tmp_path):
    """Fresh database with T1-T7 (October) and S1-S4 (September)."""
    c = connect(tmp_path / "compass_test.db")
    seed(c, load_fixture())
    seed(c, load_fixture(SEP_FIXTURE), allow_other_data=True)
    yield c
    c.close()


@pytest.fixture
def oct_only(tmp_path):
    """T1-T7 only: September is missing."""
    c = connect(tmp_path / "compass_oct.db")
    seed(c, load_fixture())
    yield c
    c.close()


def row(id_, kind, category, merchant, cents, day="2026-10-05"):
    return LedgerRow(id_, day, kind, category, merchant, cents)


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------

def test_ledger_applies_aliases_and_period_bounds(con):
    rows = ledger(con, "2026-09-01", "2026-10-01")
    assert [r.id for r in rows] == ["S1", "S2", "S3", "S4"]
    assert [r.merchant for r in rows] == ["Starbucks", "Amazon", "Trader Joe's", "Paycheck"]
    assert all(type(r.amount_cents) is int for r in rows)
    # Half-open: T7 (Nov 4) is not in October.
    assert "T7" not in [r.id for r in ledger(con, date(2026, 10, 1), date(2026, 11, 1))]


# ---------------------------------------------------------------------------
# Golden: the whole pipeline on September -> October
# ---------------------------------------------------------------------------

def test_golden_candidates(con):
    run = wrapped_insights(con, OCT)
    got = [{"kind": c.kind, "entity": c.entity, "before_cents": c.before_cents,
            "after_cents": c.after_cents, "pct_change": str(c.pct), "evidence_ids": list(c.evidence_ids)}
           for c in run.candidates]
    assert got == GOLDEN["candidates"]
    assert list(run.statuses) == GOLDEN["statuses"]
    assert list(run.warnings) == GOLDEN["warnings"]


def test_golden_scores_and_order(con):
    run = wrapped_insights(con, OCT)
    ok, _ = eligibility(run.candidates)
    ordered = order(score(ok))
    assert {c.entity: str(s) for s, c in ordered} == GOLDEN["scores"]
    assert [c.entity for _, c in ordered] == GOLDEN["order"]
    assert all(isinstance(s, Decimal) for s, _ in ordered)


def test_golden_cards_and_drops(con):
    run = wrapped_insights(con, OCT)
    assert [{"rank": k.rank, "kind": k.candidate.kind, "entity": k.candidate.entity,
             "score": str(k.score), "text": k.text} for k in run.cards] == GOLDEN["cards"]
    assert [{"entity": d.candidate.entity, "reason": d.reason} for d in run.dropped] == GOLDEN["dropped"]


# ---------------------------------------------------------------------------
# Acceptance: no repeated same-merchant / same-evidence cards, no unsupported claims
# ---------------------------------------------------------------------------

def test_no_card_pair_shares_half_its_evidence(con):
    cards = wrapped_insights(con, OCT).cards
    for i, a in enumerate(cards):
        for b in cards[i + 1:]:
            assert overlap(a.candidate.evidence_ids, b.candidate.evidence_ids) < DUP_OVERLAP


def test_no_repeated_merchant_cards(con):
    merchants = [k.candidate.entity for k in wrapped_insights(con, OCT).cards
                 if k.candidate.kind == "merchant_change"]
    assert len(merchants) == len(set(merchants))


def test_every_card_has_enough_evidence_and_a_baseline(con):
    for k in wrapped_insights(con, OCT).cards:
        assert len(k.candidate.evidence_ids) >= 3
        assert k.candidate.pct is not None


def test_card_numbers_recompute_from_evidence(con):
    """Every number in the card text comes back from the evidence rows alone."""
    rows = {r.id: r for r in ledger(con, "2026-09-01", "2026-11-01")}
    for k in wrapped_insights(con, OCT).cards:
        c = k.candidate
        before = -sum(rows[i].amount_cents for i in c.evidence_ids if rows[i].posted_date < "2026-10-01")
        after = -sum(rows[i].amount_cents for i in c.evidence_ids if rows[i].posted_date >= "2026-10-01")
        assert (before, after) == (c.before_cents, c.after_cents)


def test_transfers_income_and_other_months_never_used_as_evidence(con):
    for c in wrapped_insights(con, OCT).candidates:
        assert not {"T5", "T6", "T7", "S4"} & set(c.evidence_ids)


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------

def test_same_data_same_cards(con):
    a = run_to_json(wrapped_insights(con, OCT))
    b = run_to_json(wrapped_insights(con, OCT))
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_shuffled_input_gives_same_ranking(con):
    cands = list(wrapped_insights(con, OCT).candidates)
    expected = [(k.rank, k.candidate.entity, k.score) for k in rank(cands)[0]]
    rng = random.Random(541)
    for _ in range(20):
        rng.shuffle(cands)
        assert [(k.rank, k.candidate.entity, k.score) for k in rank(cands)[0]] == expected


def test_tie_on_score_and_kind_breaks_by_entity():
    a = Candidate("category_change", "Bakery", 1000, 2000, ("A1", "A2", "A3"))
    b = Candidate("category_change", "Arcade", 1000, 2000, ("B1", "B2", "B3"))
    assert [c.entity for _, c in order(score([a, b]))] == ["Arcade", "Bakery"]


# ---------------------------------------------------------------------------
# Eligibility and edge cases
# ---------------------------------------------------------------------------

def test_exactly_three_rows_is_eligible_two_is_not():
    three = Candidate("category_change", "Coffee", 100, 200, ("a", "b", "c"))
    two = Candidate("category_change", "Tea", 100, 200, ("d", "e"))
    ok, dropped = eligibility([three, two])
    assert ok == [three]
    assert [(d.candidate.entity, d.reason) for d in dropped] == [("Tea", "fewer than 3 transactions")]


def test_zero_baseline_is_dropped_as_no_baseline():
    new = Candidate("category_change", "Gym", 0, 9000, ("g1", "g2", "g3"))
    cards, dropped = rank([new])
    assert cards == []
    assert [d.reason for d in dropped] == [REASON_NO_BASELINE]


def test_all_weak_candidates_give_no_cards():
    prev = [row("p1", "expense", "Coffee", "Starbucks", -500, "2026-09-02")]
    curr = [row("c1", "expense", "Coffee", "Starbucks", -700)]
    cards, dropped = rank(candidates_from_rows(prev, curr))
    assert cards == [] and len(dropped) == 3        # total, category, merchant: 2 rows each


def test_empty_ledger_gives_only_an_empty_total():
    cands = candidates_from_rows([], [])
    assert [(c.kind, c.before_cents, c.after_cents) for c in cands] == [("total_change", 0, 0)]
    cards, dropped = rank(cands)
    assert cards == []
    assert [d.reason for d in dropped] == ["fewer than 3 transactions"]


def test_cap_at_five_cards():
    cands = [Candidate("category_change", f"Cat{i}", 1000, 1000 + 100 * i,
                       tuple(f"{i}-{j}" for j in range(3))) for i in range(1, 9)]
    cards, dropped = rank(cands)
    assert len(cards) == 5
    assert dropped == []                     # not reached != dropped


def test_diversity_off_keeps_duplicates_for_the_ablation(con):
    cands = wrapped_insights(con, OCT).candidates
    entities = [k.candidate.entity for k in rank(cands, diversity=False)[0]]
    assert entities == ["All", "Coffee", "Starbucks", "Shopping", "Amazon"]


def test_missing_previous_month_gives_no_cards(oct_only):
    run = wrapped_insights(oct_only, OCT)
    assert run.statuses == ("missing", "full")
    assert run.warnings == ("missing_period",)
    assert run.cards == () and run.candidates == ()


def test_partial_current_month_warns(con):
    run = wrapped_insights(con, date(2026, 11, 1))     # data stops on Nov 4
    assert run.statuses == ("full", "partial")
    assert run.warnings == ("partial_period",)


def test_correction_changes_the_ranking(con):
    """Re-classifying T3 as Groceries flows through transaction_details into the candidates."""
    correct_classification(con, "T3", "expense", "Groceries")
    cands = {(c.kind, c.entity): c for c in wrapped_insights(con, OCT).candidates}
    assert cands[("category_change", "Groceries")].after_cents == 4000
    assert cands[("category_change", "Shopping")].after_cents == -1500     # a net-refund month


def test_card_text_wording():
    assert card_text(Candidate("merchant_change", "Starbucks", 550, 1200, ())) == \
        "Spending at Starbucks rose 118.2% to $12.00"
    assert card_text(Candidate("category_change", "Coffee", 1200, 1200, ())) == \
        "Coffee spending was unchanged at $12.00"
    with pytest.raises(ValueError):
        card_text(Candidate("category_change", "Gym", 0, 900, ()))


def test_overlap_values():
    assert overlap(("a", "b", "c"), ("a", "b", "c")) == Decimal(1)
    assert overlap(("a",), ("b",)) == Decimal(0)
    assert overlap((), ()) == Decimal(0)
    assert overlap(("a", "b"), ("b", "c", "d", "a")) == Decimal(1) / Decimal(2)


# ---------------------------------------------------------------------------
# Step 7: saving
# ---------------------------------------------------------------------------

def test_save_writes_insights_and_resolving_evidence(con):
    run = wrapped_insights(con, OCT)
    ids = save_insights(con, run, created_at=NOW)
    assert len(ids) == GOLDEN["saved"]["insights"]
    assert con.execute("SELECT COUNT(*) FROM insights").fetchone()[0] == GOLDEN["saved"]["insights"]
    ev = con.execute("SELECT owner_id, transaction_id, role FROM evidence "
                     "WHERE owner_type = 'insight'").fetchall()
    assert len(ev) == GOLDEN["saved"]["evidence_rows"]
    assert {r["role"] for r in ev} == {"included"}
    # Every evidence row resolves to a real transaction.
    orphans = con.execute("SELECT COUNT(*) FROM evidence e LEFT JOIN transactions t "
                          "ON t.id = e.transaction_id WHERE e.owner_type = 'insight' AND t.id IS NULL")
    assert orphans.fetchone()[0] == 0


def test_saved_payload_reconciles_to_evidence(con):
    save_insights(con, wrapped_insights(con, OCT), created_at=NOW)
    for ins in con.execute("SELECT id, payload_json FROM insights"):
        p = json.loads(ins["payload_json"])
        rows = con.execute("SELECT t.posted_date, t.amount_cents FROM evidence e "
                           "JOIN transactions t ON t.id = e.transaction_id "
                           "WHERE e.owner_type = 'insight' AND e.owner_id = ?", (ins["id"],)).fetchall()
        before = -sum(r["amount_cents"] for r in rows if r["posted_date"] < "2026-10-01")
        after = -sum(r["amount_cents"] for r in rows if r["posted_date"] >= "2026-10-01")
        assert (before, after) == (p["before_cents"], p["after_cents"])
        assert p["rules"]["min_evidence"] == 3
        assert isinstance(p["score"], str) and isinstance(p["pct_change"], str)


def test_save_twice_does_not_duplicate(con):
    run = wrapped_insights(con, OCT)
    first = save_insights(con, run, created_at=NOW)
    second = save_insights(con, run, created_at=NOW)
    assert first == second
    assert con.execute("SELECT COUNT(*) FROM insights").fetchone()[0] == 3
    assert con.execute("SELECT COUNT(*) FROM evidence WHERE owner_type = 'insight'").fetchone()[0] == 13


def test_save_never_changes_transactions(con):
    before = [tuple(r) for r in con.execute("SELECT * FROM transactions ORDER BY id")]
    save_insights(con, wrapped_insights(con, OCT), created_at=NOW)
    assert [tuple(r) for r in con.execute("SELECT * FROM transactions ORDER BY id")] == before


def test_clear_all_data_still_works_after_save(con):
    from compass.db import clear_all_data
    save_insights(con, wrapped_insights(con, OCT), created_at=NOW)
    clear_all_data(con)
    assert con.execute("SELECT COUNT(*) FROM insights").fetchone()[0] == 0
