# tests/python/test_card_xray.py
#
# Ticket CMP-1121-D2-01 (ticket 15, Gate 4): Financial X-Ray for every Wrapped card.
# Acceptance: "Seven-card source inspection works."
# Guide success: every card and award opens a breakdown whose check passes on the fixture; the
# broken-evidence test hides the card.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_card_xray.py (NEW file)
#   Tests:     compass/xray.py   -> explain, reconcile, rule_*, check_rows (ticket 15 section)
#              compass/wrapped.py -> wrapped_cards, save_wrapped_cards, streak_rows (section 8)
#              compass/awards.py  -> award_from_payload
#   Data:      fixtures/synthetic_oct.json (T1-T7) + fixtures/synthetic_sep.json (S1-S4)
#   Expected values are worked out by hand from the Week 2 guide (pages 30-32), never copied
#   from the code's output.

import logging
from dataclasses import replace
from pathlib import Path

import pytest

from compass import awards, wrapped, xray
from compass.analytics import LedgerRow
from compass.awards import CATEGORY_KING, REFUND_HERO, Award
from compass.db import connect, correct_classification
from compass.seed_synthetic import load_fixture, seed

FIXTURES = Path(__file__).resolve().parent / "fixtures"
MONTH = "2026-10"
FIXED_TIME = "2026-12-10T00:00:00+00:00"

# Hand-worked October cards (guide page 30-32 + ticket 13's worked example).
# key: (rule, headline, check text, {group label: (ids, total text)}, excluded ids)
GOLDEN_CARDS = {
    "total_spent": ("money", 3700, "Check: these rows add up to $37.00 OK",
                    {"Sources": (["T1", "T2", "T3", "T4"], "$37.00")}, ["T5", "T6"]),
    "mom_change": ("pct_mom", "-56.7", "Check: ($37.00 - $85.50) / $85.50 = -56.7% OK",
                   {"September 2026": (["S1", "S2", "S3"], "$85.50"),
                    "October 2026": (["T1", "T2", "T3", "T4"], "$37.00")}, ["S4", "T5", "T6"]),
    "top_category": ("pct_share", "67.6", "Check: $25.00 / $37.00 = 67.6% OK",
                     {"Shopping (part)": (["T3", "T4"], "$25.00"),
                      "All spending": (["T1", "T2", "T3", "T4"], "$37.00")}, ["T5", "T6"]),
    "top_merchant": ("money", 2500, "Check: these rows add up to $25.00 OK",
                     {"Sources": (["T3", "T4"], "$25.00")}, []),
    "biggest_purchase": ("single", 4000, "Check: 1 purchase of $40.00 OK",
                         {"Sources": (["T3"], "$40.00")}, []),
    "spending_streak": ("streak", 1, "Check: 1 day in a row OK",
                        {"Sources": (["T1"], "$5.75")}, []),
}
HEADLINES = {
    "total_spent": "$37.00",
    "mom_change": "-56.7%",
    "top_category": "Shopping - 67.6% of your spending",
    "top_merchant": "Amazon - $25.00",
    "biggest_purchase": "Amazon - $40.00",
    "spending_streak": "1 day in a row",
}


@pytest.fixture
def con(tmp_path):
    c = connect(tmp_path / "compass_card_xray.db")
    seed(c, load_fixture())
    seed(c, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    yield c
    c.close()


def saved(con, month=MONTH):
    wrapped.save_wrapped_cards(con, month, created_at=FIXED_TIME)
    return {c["key"]: c for c in wrapped.saved_wrapped_cards(con, month)}


def row(id_, cents, kind="expense", category="Coffee", merchant="Cafe", day="2026-10-05"):
    return LedgerRow(id_, day, kind, category, merchant, cents)


# ---------------------------------------------------------------------------
# 1. Every card opens a breakdown whose check passes (the acceptance criterion)
# ---------------------------------------------------------------------------

def test_october_has_all_six_metric_cards(con):
    assert list(saved(con)) == list(wrapped.CARD_KEYS)


@pytest.mark.parametrize("key", list(GOLDEN_CARDS))
def test_card_xray_reconciles(con, key):
    rule, headline, text, groups, excluded = GOLDEN_CARDS[key]
    card = saved(con)[key]
    assert card["rule"] == rule and card["headline"] == headline
    assert card["headline_text"] == HEADLINES[key]
    x = xray.explain(con, "insight", card["id"])
    assert x["state"] == "ready", x["check"]
    assert x["check"]["matches"] is True
    assert x["check"]["recomputed"] == headline
    assert x["check"]["text"] == text
    assert {g["label"]: ([r["id"] for r in g["rows"]], g["total_text"]) for g in x["groups"]} == groups
    assert [r["id"] for r in x["excluded"]] == excluded


def test_percentage_cards_list_part_before_whole_and_earlier_month_first(con):
    cards = saved(con)
    mom = xray.explain(con, "insight", cards["mom_change"]["id"])
    share = xray.explain(con, "insight", cards["top_category"]["id"])
    assert [g["reason"] for g in mom["groups"]] == ["previous_period", "current_period"]
    assert [g["reason"] for g in share["groups"]] == ["numerator", "denominator"]


def test_award_cards_reconcile(con):
    awards.save_awards(con, awards.awards_for_month(con, MONTH), created_at=FIXED_TIME)
    found = {a["name"]: xray.explain(con, "insight", a["id"]) for a in awards.saved_awards(con, MONTH)}
    assert set(found) == {"Most Loyal", "Big Ticket"}
    assert found["Most Loyal"]["state"] == "ready"
    assert found["Most Loyal"]["check"]["text"] == "Check: 2 visits OK"       # guide page 32
    assert found["Most Loyal"]["metric"]["rule"] == "count"
    assert found["Big Ticket"]["state"] == "ready"
    assert found["Big Ticket"]["check"]["text"] == "Check: 1 purchase of $40.00 OK"


def test_skipped_award_types_also_reconcile_when_saved(con):
    """Refund Hero (refund rule) and Category King (money rule) aren't picked in October, so they
    are saved here on purpose to prove every award metric has a working check."""
    run = awards.awards_for_month(con, MONTH)
    extra = (Award(REFUND_HERO, "Amazon", "merchant", "refund_cents", 1500, ("T4",)),
             Award(CATEGORY_KING, "Shopping", "category", "net_spend_cents", 2500, ("T3", "T4")))
    awards.save_awards(con, replace(run, picked=extra), created_at=FIXED_TIME)
    found = {a["name"]: xray.explain(con, "insight", a["id"]) for a in awards.saved_awards(con, MONTH)}
    assert found[REFUND_HERO]["metric"]["rule"] == "refund"
    assert found[REFUND_HERO]["check"]["text"] == "Check: refunds add up to $15.00 OK"
    assert found[CATEGORY_KING]["metric"]["rule"] == "money"
    assert found[CATEGORY_KING]["check"]["text"] == "Check: these rows add up to $25.00 OK"
    assert all(x["state"] == "ready" for x in found.values())


def test_award_from_payload_round_trips(con):
    run = awards.awards_for_month(con, MONTH)
    awards.save_awards(con, run, created_at=FIXED_TIME)
    assert tuple(awards.award_from_payload(p) for p in awards.saved_awards(con, MONTH)) == run.picked


def test_explain_carries_dev4_payload_fields(con):
    x = xray.explain(con, "insight", saved(con)["total_spent"]["id"])
    for field in ("period_label", "coverage", "metric", "headline_text", "included_ids",
                  "excluded", "corrections", "check", "state"):
        assert field in x
    assert x["period_label"] == "October 2026" and x["coverage"] == "full"
    assert x["metric"]["definition"]


# ---------------------------------------------------------------------------
# 2. Fail closed: broken evidence, corrections and changed types hide the card
# ---------------------------------------------------------------------------

def test_broken_evidence_hides_the_card(con, caplog):
    """The guide's required test: deliberately broken evidence proves the card is hidden."""
    card = saved(con)["top_category"]
    con.execute("DELETE FROM evidence WHERE owner_id = ? AND transaction_id = 'T4' AND reason = 'numerator'",
                (card["id"],))
    con.commit()
    with caplog.at_level(logging.WARNING, logger="compass.xray"):
        x = xray.explain(con, "insight", card["id"])
    assert x["state"] == "hidden" and x["reason"] == "mismatch"
    assert x["hidden_text"] == "These sources don't add up, so this card is hidden."
    assert x["check"]["recomputed"] == "108.1"        # 4000 / 3700 without the refund - not 67.6
    assert "xray_card_hidden" in caplog.text


def test_swapped_evidence_row_hides_single_purchase_card(con):
    card = saved(con)["biggest_purchase"]
    con.execute("UPDATE evidence SET transaction_id = 'T1' WHERE owner_id = ?", (card["id"],))
    con.commit()
    x = xray.explain(con, "insight", card["id"])
    assert x["state"] == "hidden" and x["check"]["recomputed"] == 575


def test_extra_evidence_row_hides_single_purchase_card(con):
    card = saved(con)["biggest_purchase"]
    con.execute("INSERT INTO evidence(owner_type, owner_id, transaction_id, role, reason) "
                "VALUES('insight', ?, 'T1', 'included', NULL)", (card["id"],))
    con.commit()
    x = xray.explain(con, "insight", card["id"])
    assert x["state"] == "hidden"
    assert "2 rows, expected exactly 1" in x["check"]["problems"]


def test_recategorised_row_hides_top_category_until_regenerated(con):
    """Guide page 32: T3 re-categorised to Gifts after the card was saved."""
    cards = saved(con)
    correct_classification(con, "T3", "expense", "Gifts")
    x = xray.explain(con, "insight", cards["top_category"]["id"])
    assert x["state"] == "hidden" and x["reason"] == "mismatch"
    assert "T3 is no longer in Shopping" in x["check"]["problems"]
    assert x["corrections"] == ["T3"]
    shown = [r for g in x["groups"] for r in g["rows"] if r["id"] == "T3"]
    assert shown and all(r["category_text"] == "Gifts (changed by you)" for r in shown)
    # Every other card is hidden too: the data changed after the cards were made.
    for key in ("total_spent", "top_merchant", "biggest_purchase"):
        other = xray.explain(con, "insight", cards[key]["id"])
        assert other["state"] == "hidden" and other["reason"] == "stale"
    # Regenerate: new cards from the corrected data, all checks pass.
    regenerated = saved(con)
    assert regenerated["top_category"]["headline_text"] == "Gifts - 76.9% of your spending"
    assert all(xray.explain(con, "insight", c["id"])["state"] == "ready" for c in regenerated.values())


def test_row_retyped_as_transfer_breaks_the_money_rule(con):
    card = saved(con)["total_spent"]
    correct_classification(con, "T3", "transfer", "Transfer")
    x = xray.explain(con, "insight", card["id"])
    assert x["state"] == "hidden" and x["reason"] == "mismatch"
    assert "T3 is now 'transfer'" in x["check"]["problems"]


def test_tampered_headline_hides_the_card(con):
    card = saved(con)["total_spent"]
    con.execute("UPDATE insights SET payload_json = json_set(payload_json, '$.headline', 3800) WHERE id = ?",
                (card["id"],))
    con.commit()
    x = xray.explain(con, "insight", card["id"])
    assert x["state"] == "hidden" and x["check"]["recomputed"] == 3700 and x["metric"]["shown"] == 3800


def test_unknown_card_and_missing_evidence_are_hidden(con):
    assert xray.explain(con, "insight", "wcd_doesnotexist")["reason"] == "missing"
    card = saved(con)["spending_streak"]
    con.execute("DELETE FROM evidence WHERE owner_id = ?", (card["id"],))
    con.commit()
    x = xray.explain(con, "insight", card["id"])
    assert x["state"] == "hidden" and x["hidden_text"] == "This card has no saved sources, so it is hidden."


def test_bad_owner_type_is_rejected(con):
    with pytest.raises(ValueError):
        xray.explain(con, "award", "anything")


def test_unknown_rule_fails_closed(con):
    card = saved(con)["total_spent"]
    con.execute("UPDATE insights SET payload_json = json_set(payload_json, '$.rule', 'median') WHERE id = ?",
                (card["id"],))
    con.commit()
    assert xray.explain(con, "insight", card["id"])["state"] == "hidden"


def test_hidden_log_line_has_no_merchant_or_description(con, caplog):
    card = saved(con)["top_merchant"]
    con.execute("DELETE FROM evidence WHERE owner_id = ? AND transaction_id = 'T4'", (card["id"],))
    con.commit()
    with caplog.at_level(logging.WARNING, logger="compass.xray"):
        xray.explain(con, "insight", card["id"])
    assert "xray_card_hidden" in caplog.text
    for secret in ("Amazon", "AMZN", "Starbucks"):
        assert secret not in caplog.text


# ---------------------------------------------------------------------------
# 3. Reconciliation rules, one per card type (pure)
# ---------------------------------------------------------------------------

def test_money_rule_nets_refunds_and_checks_scope():
    rows = [row("A", -4000, merchant="Amazon"), row("B", 1500, "refund", merchant="Amazon")]
    assert xray.rule_money(rows, 2500, {"merchant": "Amazon"})["matches"] is True
    assert xray.rule_money(rows, 2499, {"merchant": "Amazon"})["matches"] is False   # no tolerance
    assert xray.rule_money(rows, 2500, {"merchant": "Target"})["matches"] is False


def test_count_rule_counts_expenses_only():
    assert xray.rule_count([row("A", -575), row("B", -625)], 2)["matches"] is True
    assert xray.rule_count([row("A", -575), row("B", 300, "refund")], 2)["matches"] is False


def test_single_rule_needs_exactly_one_expense():
    assert xray.rule_single([row("A", -4000)], 4000)["matches"] is True
    assert xray.rule_single([], 4000)["matches"] is False
    assert xray.rule_single([row("A", -4000), row("B", -1)], 4000)["matches"] is False


def test_refund_rule_rejects_an_expense_row():
    assert xray.rule_refund([row("A", 1500, "refund")], 1500)["matches"] is True
    assert xray.rule_refund([row("A", 1500, "refund"), row("B", -1, "expense")], 1499)["matches"] is False


def test_mom_rule_no_baseline_is_never_a_match():
    zero_prev = [row("P", -500, day="2026-09-05"), row("Q", 500, "refund", day="2026-09-06")]
    check = xray.rule_pct_mom(zero_prev, [row("C", -100)], "0.0")
    assert check["matches"] is False and check["recomputed"] is None


def test_share_rule_zero_denominator_and_part_outside_whole():
    refund_only = [row("R", 500, "refund")]
    assert xray.rule_pct_share(refund_only, refund_only, "100.0")["matches"] is False
    part = [row("A", -100, category="Coffee")]
    whole = [row("B", -100, category="Shopping")]
    assert xray.rule_pct_share(part, whole, "100.0", {"category": "Coffee"})["matches"] is False


def test_share_rule_uses_half_up_rounding():
    part = [row("A", -1, category="Coffee")]
    whole = part + [row("B", -1, category="Gym"), row("C", -1, category="Pets")]
    assert xray.rule_pct_share(part, whole, "33.3", {"category": "Coffee"})["matches"] is True


def test_streak_rule_needs_consecutive_days():
    run = [row("A", -1, day="2026-11-01"), row("B", -1, day="2026-11-02"), row("C", -1, day="2026-11-03")]
    assert xray.rule_streak(run, 3)["matches"] is True
    gap = run[:2] + [row("D", -1, day="2026-11-05")]
    assert xray.rule_streak(gap, 3)["matches"] is False
    same_day = run + [row("E", -2, day="2026-11-03")]
    assert xray.rule_streak(same_day, 3)["matches"] is True       # one day counts once


def test_unknown_rule_is_never_a_match():
    assert xray.reconcile("median", {None: [row("A", -1)]}, 1)["matches"] is False


def test_check_rows_for_what_if_and_guess(con):
    from compass.analytics import ledger
    rows = {r.id: r for r in ledger(con, "2026-10-01", "2026-11-01")}
    what_if = xray.check_rows("count", [rows["T1"], rows["T2"]], 2, {"merchant": "Starbucks"})
    assert what_if["text"] == "Check: 2 purchases OK"
    guess = xray.check_rows("money", [rows[i] for i in ("T1", "T2", "T3", "T4")], 3700)
    assert guess["text"] == "Check: these rows add up to $37.00 OK"


# ---------------------------------------------------------------------------
# 4. Saving the cards, streak rows, months that get no cards
# ---------------------------------------------------------------------------

def test_streak_rows_picks_the_longest_and_earliest_run():
    rows = [row("A", -1, day="2026-11-01"), row("B", -1, day="2026-11-02"), row("C", -1, day="2026-11-03"),
            row("D", -1, day="2026-11-05"), row("E", -1, day="2026-11-03"), row("F", 5, "refund", day="2026-11-04")]
    assert [r.id for r in wrapped.streak_rows(rows)] == ["A", "B", "C", "E"]
    assert wrapped.longest_streak(rows) == 3
    tie = [row("X", -1, day="2026-10-03"), row("Y", -1, day="2026-10-10")]
    assert [r.id for r in wrapped.streak_rows(tie)] == ["X"]
    assert wrapped.streak_rows([]) == []


def test_save_is_idempotent_and_keeps_awards(con):
    awards.save_awards(con, awards.awards_for_month(con, MONTH), created_at=FIXED_TIME)
    first = wrapped.save_wrapped_cards(con, MONTH, created_at=FIXED_TIME)
    second = wrapped.save_wrapped_cards(con, MONTH, created_at=FIXED_TIME)
    assert first == second and len(first) == 6
    n_cards = con.execute("SELECT COUNT(*) FROM insights WHERE kind = 'wrapped_card'").fetchone()[0]
    n_awards = con.execute("SELECT COUNT(*) FROM insights WHERE kind = 'award'").fetchone()[0]
    assert (n_cards, n_awards) == (6, 2)


def test_ensure_saves_only_when_nothing_is_saved(con):
    first = wrapped.ensure_wrapped_cards(con, MONTH)
    correct_classification(con, "T1", "expense", "Treats")
    again = wrapped.ensure_wrapped_cards(con, MONTH)      # NOT silently re-made
    assert [c["id"] for c in first] == [c["id"] for c in again]


def test_bad_transaction_id_saves_nothing(con, monkeypatch):
    real = wrapped.cards_for_month

    def broken(c, month):
        run = real(c, month)
        run["cards"][-1]["evidence"].append(["NOPE", "included", None])
        return run

    monkeypatch.setattr(wrapped, "cards_for_month", broken)
    with pytest.raises(Exception):
        wrapped.save_wrapped_cards(con, MONTH, created_at=FIXED_TIME)
    assert con.execute("SELECT COUNT(*) FROM insights WHERE kind = 'wrapped_card'").fetchone()[0] == 0


def test_september_has_no_mom_card(con):
    run = wrapped.cards_for_month(con, "2026-09")
    assert "mom_change" not in [c["key"] for c in run["cards"]]
    assert {"key": "mom_change", "reason": "no_previous_month"} in run["not_offered"]


def test_partial_month_gets_no_cards(con):
    run = wrapped.cards_for_month(con, "2026-11")
    assert run["status"] == "not_offered" and run["cards"] == []
    assert wrapped.save_wrapped_cards(con, "2026-11") == []


def test_saving_cards_does_not_change_transaction_data(con):
    from compass.evidence import data_version
    before = data_version(con)
    saved(con)
    assert data_version(con) == before


# ---------------------------------------------------------------------------
# 5. Exclusions in plain words
# ---------------------------------------------------------------------------

def test_excluded_rows_read_as_words(con):
    x = xray.explain(con, "insight", saved(con)["mom_change"]["id"])
    lines = xray.card_excluded_lines(x)
    assert "2026-10-25 Transfer to Savings (-$200.00): transfer between your accounts" in lines
    assert any(line.endswith("income, not spending") for line in lines)
    assert all(r["reason_text"] not in ("transfer", "income", "unknown") for r in x["excluded"])


def test_unknown_reason_code_gets_generic_words(con):
    card = saved(con)["total_spent"]
    con.execute("UPDATE evidence SET reason = 'mystery' WHERE owner_id = ? AND role = 'excluded'", (card["id"],))
    con.commit()
    x = xray.explain(con, "insight", card["id"])
    assert {r["reason_text"] for r in x["excluded"]} == {"not counted for this card"}
