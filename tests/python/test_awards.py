# tests/python/test_awards.py
#
# Ticket CMP-1119-D2-04 (Gate 3): Money Awards generator - golden, tie-break, eligibility,
# diversity, reconciliation, correction, save and determinism tests.
# Acceptance: "Award supported by named metrics and evidence."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_awards.py (NEW file)
#   Tests:     compass/awards.py (ticket 12)
#   Data:      fixtures/synthetic_oct.json (T1-T7), fixtures/synthetic_sep.json (S1-S4),
#              fixtures/golden_awards.json (expected values, worked out by hand)

import json
import random
import sqlite3
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from compass import awards, overview, xray
from compass.analytics import LedgerRow, ledger
from compass.awards import (
    AWARD_KIND,
    AWARDS,
    BIG_TICKET,
    CATEGORY_KING,
    MOST_LOYAL,
    REFUND_HERO,
    Award,
    award_sentence,
    awards_for_month,
    awards_from_rows,
    big_ticket,
    card_payload,
    cards,
    category_king,
    most_loyal,
    pick_awards,
    refund_hero,
    run_to_json,
    save_awards,
    saved_awards,
    source_rows,
    value_from_evidence,
    value_text,
)
from compass.db import connect, correct_classification
from compass.insights import save_insights, wrapped_insights
from compass.seed_synthetic import load_fixture, seed

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOLDEN = json.loads((FIXTURES / "golden_awards.json").read_text(encoding="utf-8"))
BY_NAME = {MOST_LOYAL: most_loyal, BIG_TICKET: big_ticket, REFUND_HERO: refund_hero,
           CATEGORY_KING: category_king}
FIXED_TIME = "2026-12-10T00:00:00+00:00"


def make_db(tmp_path, with_september: bool):
    c = connect(tmp_path / "compass_awards.db")
    seed(c, load_fixture())
    if with_september:
        seed(c, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    return c


@pytest.fixture
def con(tmp_path):
    """T1-T7 (October full, November partial) + S1-S4 (September full)."""
    c = make_db(tmp_path, with_september=True)
    yield c
    c.close()


def rows_of(raw):
    return [LedgerRow(i, d, k, cat, m, cents) for i, d, k, cat, m, cents in raw]


def row(id_, cents, kind="expense", category="Coffee", merchant="Cafe", day="2026-10-05"):
    return LedgerRow(id_, day, kind, category, merchant, cents)


# ---------- golden months (the guide's October and September tables) ----------

@pytest.mark.parametrize("case", GOLDEN["months"], ids=[c["name"] for c in GOLDEN["months"]])
def test_golden_month(tmp_path, case):
    c = make_db(tmp_path, case["seed_september"])
    try:
        run = awards_for_month(c, case["month"])
    finally:
        c.close()
    assert run.status == case["status"]
    if run.status != "ok":
        assert run.reason == case["reason"]
        assert run.picked == () and run.skipped == () and run.not_eligible == ()
        return
    got = [{"name": a.name, "winner": a.winner, "winner_kind": a.winner_kind, "metric": a.metric,
            "value": a.value, "evidence_ids": list(a.evidence_ids)} for a in run.picked]
    want = [{k: p[k] for k in ("name", "winner", "winner_kind", "metric", "value", "evidence_ids")}
            for p in case["picked"]]
    assert got == want
    for card, p in zip(cards(run), case["picked"]):
        assert card["value_text"] == p["value_text"]
        assert card["sentence"] == p["sentence"]
        assert card["title"] == f"Award: {p['name']}"
    assert [{"name": s.award.name, "winner": s.award.winner, "value": s.award.value,
             "evidence_ids": list(s.award.evidence_ids), "reason": s.reason} for s in run.skipped] \
        == case["skipped"]
    assert list(run.not_eligible) == case["not_eligible"]


def test_october_acceptance_line(con):
    """Every awarded card has a named metric, a value and evidence rows that resolve."""
    run = awards_for_month(con, "2026-10")
    ids = {r.id for r in run.rows}
    assert run.picked
    for a in run.picked:
        assert a.metric in {"visit_count", "largest_expense_cents", "refund_cents", "net_spend_cents"}
        assert type(a.value) is int and a.value > 0
        assert a.evidence_ids and set(a.evidence_ids) <= ids
        assert value_from_evidence(a, run.rows) == a.value


# ---------- tie-breaks and eligibility (small custom row sets) ----------

@pytest.mark.parametrize("case", GOLDEN["tie_breaks"], ids=[c["name"] for c in GOLDEN["tie_breaks"]])
def test_tie_break(case):
    rows = rows_of(case["rows"])
    award = BY_NAME[case["award"]](rows)
    assert award is not None
    assert (award.winner, award.value, list(award.evidence_ids)) == \
        (case["winner"], case["value"], case["evidence_ids"])
    # Input order never matters.
    assert BY_NAME[case["award"]](list(reversed(rows))) == award


@pytest.mark.parametrize("case", GOLDEN["not_eligible"], ids=[c["name"] for c in GOLDEN["not_eligible"]])
def test_not_eligible(case):
    assert BY_NAME[case["award"]](rows_of(case["rows"])) is None


def test_no_rows_no_awards():
    picked, skipped, not_eligible = pick_awards([])
    assert picked == () and skipped == ()
    assert list(not_eligible) == [MOST_LOYAL, BIG_TICKET, REFUND_HERO, CATEGORY_KING]


def test_only_transfers_and_income_give_no_awards():
    rows = [row("T5", -20000, "transfer", "Transfer", "Transfer to Savings"),
            row("T6", 200000, "income", "Income", "Paycheck")]
    assert pick_awards(rows)[0] == ()


def test_big_ticket_is_the_most_negative_amount_not_max():
    """Guard: expenses are negative, so 'largest' = min(amount_cents). max() would pick $1.00."""
    rows = [row("E1", -100, merchant="Small"), row("E2", -9900, merchant="Large")]
    award = big_ticket(rows)
    assert (award.winner, award.value, award.evidence_ids) == ("Large", 9900, ("E2",))


def test_most_loyal_needs_two_visits_even_when_it_is_the_only_merchant():
    assert most_loyal([row("E1", -500)]) is None
    assert most_loyal([row("E1", -500), row("E2", -500, day="2026-10-06")]).value == 2


def test_refunds_do_not_count_as_visits():
    rows = [row("E1", -500, merchant="Shop"), row("R1", 200, "refund", merchant="Shop")]
    assert most_loyal(rows) is None


def test_category_king_ignores_transfer_income_unknown():
    rows = [row("E1", -500, category="Coffee"),
            row("T5", -90000, "transfer", "Transfer", "Savings"),
            row("U1", -80000, "unknown", "Uncategorized", "Mystery"),
            row("I1", 200000, "income", "Income", "Paycheck")]
    award = category_king(rows)
    assert (award.winner, award.value, award.evidence_ids) == ("Coffee", 500, ("E1",))


def test_no_award_evidence_contains_excluded_rows(con):
    for month in ("2026-09", "2026-10"):
        run = awards_for_month(con, month)
        excluded = {r.id for r in run.rows if r.kind not in ("expense", "refund")}
        for a in run.picked + tuple(s.award for s in run.skipped):
            assert not set(a.evidence_ids) & excluded


# ---------- diversity ----------

def test_one_award_per_merchant():
    rows = [row("E1", -500, merchant="Shop", category="A"), row("E2", -500, merchant="Shop", category="A",
                                                                day="2026-10-06"),
            row("E3", -400, merchant="Other", category="B")]
    picked, skipped, _ = pick_awards(rows)
    assert [a.name for a in picked] == [MOST_LOYAL]          # Big Ticket (Shop, E1) is skipped
    assert skipped[0].award.name == BIG_TICKET
    assert skipped[0].reason == "Shop already has an award"


def test_overlap_exactly_half_is_skipped_and_one_third_is_kept():
    big = Award(BIG_TICKET, "Shop", "merchant", "largest_expense_cents", 900, ("E1",))
    half = Award(CATEGORY_KING, "A", "category", "net_spend_cents", 1000, ("E1", "E2"))
    third = Award(CATEGORY_KING, "A", "category", "net_spend_cents", 1000, ("E1", "E2", "E3"))
    fns_half = [lambda rows: big, lambda rows: half]
    fns_third = [lambda rows: big, lambda rows: third]
    for fn in fns_half + fns_third:
        fn.award_name = "x"
    picked, skipped, _ = pick_awards([], fns_half)
    assert [a.name for a in picked] == [BIG_TICKET]
    assert skipped[0].reason == "50% evidence overlap with Big Ticket"
    picked, skipped, _ = pick_awards([], fns_third)
    assert [a.name for a in picked] == [BIG_TICKET, CATEGORY_KING] and skipped == ()


def test_skipped_awards_do_not_block_later_ones():
    """Overlap is checked against PICKED awards only."""
    a = Award(MOST_LOYAL, "Shop", "merchant", "visit_count", 2, ("E1", "E2"))
    b = Award(REFUND_HERO, "Shop", "merchant", "refund_cents", 100, ("R1",))        # same merchant -> skipped
    c = Award(CATEGORY_KING, "A", "category", "net_spend_cents", 100, ("R1", "E9"))  # overlaps b only
    fns = [lambda rows: a, lambda rows: b, lambda rows: c]
    for fn in fns:
        fn.award_name = "x"
    picked, skipped, _ = pick_awards([], fns)
    assert [x.name for x in picked] == [MOST_LOYAL, CATEGORY_KING]
    assert [s.award.name for s in skipped] == [REFUND_HERO]


def test_category_king_not_blocked_by_merchant_rule():
    """Category King's winner is a category: only the overlap rule applies to it."""
    rows = [row("E1", -500, merchant="Shop", category="Shop"),
            row("E2", -500, merchant="Shop", category="Shop", day="2026-10-06"),
            row("E3", -400, merchant="Other", category="Shop", day="2026-10-07"),
            row("E4", -300, merchant="Other", category="Shop", day="2026-10-08")]
    picked, skipped, _ = pick_awards(rows)
    # Most Loyal: Shop (E1, E2); Big Ticket Shop -> same merchant; Category King "Shop" (E1-E4)
    # overlaps Most Loyal 2/4 = 50% -> skipped for overlap, not for the merchant name.
    assert [a.name for a in picked] == [MOST_LOYAL]
    king = next(s for s in skipped if s.award.name == CATEGORY_KING)
    assert king.reason == "50% evidence overlap with Most Loyal"


def test_awards_list_order_is_the_guide_order():
    assert [fn.award_name for fn in AWARDS] == [MOST_LOYAL, BIG_TICKET, REFUND_HERO, CATEGORY_KING]


# ---------- coverage ----------

@pytest.mark.parametrize("status,reason", [("partial", "partial_month"), ("unknown", "no_coverage"),
                                           ("missing", "no_data")])
def test_only_full_months_get_awards(status, reason):
    rows = [row("E1", -500), row("E2", -500, day="2026-10-06")]
    run = awards_from_rows(rows, status, "2026-10")
    assert (run.status, run.reason, run.picked) == ("not_offered", reason, ())
    assert "October 2026" in awards.not_offered_text(run)


def test_full_month_with_no_qualifying_award_is_ok_but_empty():
    run = awards_from_rows([row("I1", 200000, "income", "Income", "Paycheck")], "full", "2026-10")
    assert run.status == "ok" and run.picked == ()
    assert awards.no_awards_text(run) == "No awards in October 2026: nothing met an award rule."


# ---------- text ----------

def test_value_text_and_sentences_use_format_cents():
    big = Award(BIG_TICKET, "Shop", "merchant", "largest_expense_cents", 123456, ("E1",))
    rows = [row("E1", -123456, merchant="Shop", day="2026-10-05")]
    assert value_text(big) == "$1,234.56"
    assert award_sentence(big, "October 2026", rows) == "$1,234.56 on Oct 5, 2026"
    refund = Award(REFUND_HERO, "Shop", "merchant", "refund_cents", 1500, ("R1",))
    assert award_sentence(refund, "October 2026", []) == "$15.00 refunded in October 2026"
    king = Award(CATEGORY_KING, "Shopping", "category", "net_spend_cents", 2500, ("T3", "T4"))
    assert award_sentence(king, "October 2026", []) == "$25.00 net spending in October 2026"


def test_unknown_metric_is_rejected():
    bad = Award("Mystery", "X", "merchant", "vibes", 1, ("E1",))
    with pytest.raises(ValueError):
        value_text(bad)
    with pytest.raises(ValueError):
        value_from_evidence(bad, [row("E1", -100)])


def test_source_rows_list_the_evidence(con):
    run = awards_for_month(con, "2026-10")
    big = run.picked[1]
    assert source_rows(big, run.rows) == [{"Date": "2026-10-15", "Merchant": "Amazon", "Category": "Shopping",
                                           "Type": "expense", "Amount": "-$40.00", "ID": "T3"}]
    assert awards.sources_text(big, run.rows) == "The single largest purchase this month: $40.00."
    assert awards.sources_text(run.picked[0], run.rows) == "2 purchases at Starbucks in this month."


# ---------- reconciliation with the overview / X-Ray ----------

def test_category_king_value_matches_overview_and_xray(con):
    run = awards_for_month(con, "2026-10")
    king = next(s.award for s in run.skipped if s.award.name == CATEGORY_KING)
    data = overview.build_overview(con, "2026-10")
    target = next(t for t in xray.overview_targets(data) if t["key"] == f"category:{king.winner}")
    assert target["headline_cents"] == king.value == 2500
    assert xray.build_xray(con, target)["reconciliation"]["sum_included_cents"] == king.value


def test_most_loyal_count_matches_overview_merchant_count(con):
    run = awards_for_month(con, "2026-10")
    loyal = run.picked[0]
    data = overview.build_overview(con, "2026-10")
    line = next(m for m in data["merchants"] if m["merchant"] == loyal.winner)
    assert line["count"] == loyal.value


# ---------- corrections (source data never changes) ----------

def test_correction_changes_next_run_and_keeps_source_rows(con):
    before = con.execute("SELECT id, amount_cents, predicted_type FROM transactions ORDER BY id").fetchall()
    correct_classification(con, "T2", "transfer", "Transfer")
    run = awards_for_month(con, "2026-10")
    assert MOST_LOYAL in run.not_eligible                    # Starbucks now has 1 visit
    assert [a.name for a in run.picked] == [BIG_TICKET]
    after = con.execute("SELECT id, amount_cents, predicted_type FROM transactions ORDER BY id").fetchall()
    assert [tuple(r) for r in before] == [tuple(r) for r in after]


# ---------- determinism ----------

def test_same_data_same_awards(con):
    a = json.dumps(run_to_json(awards_for_month(con, "2026-10")), sort_keys=True)
    b = json.dumps(run_to_json(awards_for_month(con, "2026-10")), sort_keys=True)
    assert a == b


def test_shuffled_rows_same_awards(con):
    start, end = overview.month_period("2026-10")
    rows = ledger(con, start, end)
    base = pick_awards(rows)
    rng = random.Random(12)
    for _ in range(20):
        shuffled = rows[:]
        rng.shuffle(shuffled)
        assert pick_awards(shuffled) == base


def test_run_json_has_no_floats(con):
    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        else:
            assert not isinstance(x, (float, Decimal))
    walk(run_to_json(awards_for_month(con, "2026-10")))


# ---------- save ----------

def test_save_october(con):
    run = awards_for_month(con, "2026-10")
    ids = save_awards(con, run, created_at=FIXED_TIME)
    assert len(ids) == 2 and all(i.startswith("awd_") for i in ids)
    ev = con.execute("SELECT owner_id, transaction_id FROM evidence WHERE owner_type = 'insight' "
                     "ORDER BY owner_id, transaction_id").fetchall()
    assert sorted(t for _, t in ev) == ["T1", "T2", "T3"]
    saved = saved_awards(con, "2026-10")
    assert [(p["name"], p["winner"], p["value"], p["sentence"]) for p in saved] == [
        (MOST_LOYAL, "Starbucks", 2, "2 visits in October 2026"),
        (BIG_TICKET, "Amazon", 4000, "$40.00 on Oct 15, 2026")]
    assert all(p["rules_version"] == awards.RULES_VERSION for p in saved)


def test_save_is_idempotent(con):
    run = awards_for_month(con, "2026-10")
    first = save_awards(con, run, created_at=FIXED_TIME)
    second = save_awards(con, run, created_at=FIXED_TIME)
    assert first == second
    assert con.execute("SELECT COUNT(*) FROM insights WHERE kind = ?", (AWARD_KIND,)).fetchone()[0] == 2
    assert con.execute("SELECT COUNT(*) FROM evidence WHERE owner_type = 'insight'").fetchone()[0] == 3


def test_saved_evidence_resolves_to_period_rows(con):
    run = awards_for_month(con, "2026-10")
    save_awards(con, run, created_at=FIXED_TIME)
    bad = con.execute(
        "SELECT e.transaction_id FROM evidence e JOIN insights i ON i.id = e.owner_id "
        "JOIN transactions t ON t.id = e.transaction_id "
        "WHERE i.kind = 'award' AND NOT (t.posted_date >= i.period_start AND t.posted_date < i.period_end)"
    ).fetchall()
    assert bad == []


def test_correction_replaces_saved_awards(con):
    save_awards(con, awards_for_month(con, "2026-10"), created_at=FIXED_TIME)
    correct_classification(con, "T2", "transfer", "Transfer")
    ids = save_awards(con, awards_for_month(con, "2026-10"), created_at=FIXED_TIME)
    assert len(ids) == 1
    assert [p["name"] for p in saved_awards(con, "2026-10")] == [BIG_TICKET]
    assert con.execute("SELECT COUNT(*) FROM evidence WHERE owner_type = 'insight'").fetchone()[0] == 1


def test_awards_and_change_insights_coexist(con):
    from datetime import date
    save_insights(con, wrapped_insights(con, date(2026, 10, 1)), created_at=FIXED_TIME)
    n_insights = con.execute("SELECT COUNT(*) FROM insights WHERE kind != 'award'").fetchone()[0]
    assert n_insights > 0
    save_awards(con, awards_for_month(con, "2026-10"), created_at=FIXED_TIME)
    save_insights(con, wrapped_insights(con, date(2026, 10, 1)), created_at=FIXED_TIME)
    assert con.execute("SELECT COUNT(*) FROM insights WHERE kind = 'award'").fetchone()[0] == 2
    assert con.execute("SELECT COUNT(*) FROM insights WHERE kind != 'award'").fetchone()[0] == n_insights


def test_bad_evidence_id_rolls_back(con):
    run = awards_for_month(con, "2026-10")
    save_awards(con, run, created_at=FIXED_TIME)
    broken = replace(run, picked=(replace(run.picked[0], evidence_ids=("T1", "NOPE")),))
    with pytest.raises(sqlite3.IntegrityError):
        save_awards(con, broken, created_at=FIXED_TIME)
    # The earlier save is still intact.
    assert [p["name"] for p in saved_awards(con, "2026-10")] == [MOST_LOYAL, BIG_TICKET]


def test_not_offered_run_saves_nothing(con):
    run = awards_for_month(con, "2026-11")
    assert run.status == "not_offered"
    assert save_awards(con, run, created_at=FIXED_TIME) == []
    assert con.execute("SELECT COUNT(*) FROM insights WHERE kind = 'award'").fetchone()[0] == 0


def test_card_payload_is_json_safe(con):
    run = awards_for_month(con, "2026-10")
    payload = card_payload(run.picked[0], run, 1, "v")
    assert json.loads(json.dumps(payload, sort_keys=True)) == payload
