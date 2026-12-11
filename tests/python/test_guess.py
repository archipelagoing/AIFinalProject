# tests/python/test_guess.py
#
# Ticket CMP-1119-D2-02 (Gate 3): Guess the Damage engine - golden, edge, coverage,
# reconciliation and determinism tests.
# Acceptance: "$80 vs $143 yields $63; edge cases tested."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_guess.py (NEW file)
#   Tests:     compass/scenarios.py -> parse_guess, score_guess, reveal_steps, guess_target,
#              play_guess and their text helpers (ticket 11 addition)
#   Data:      fixtures/synthetic_oct.json (T1-T7), fixtures/synthetic_sep.json (S1-S4),
#              fixtures/golden_guess.json (expected values, worked out by hand)

import copy
import json
from decimal import Decimal
from pathlib import Path

import pytest

from compass import overview, xray
from compass.analytics import LedgerRow, ledger
from compass.db import connect, correct_classification
from compass.money import spending_cents
from compass.scenarios import (
    GUESS_HELP,
    GUESS_NEGATIVE,
    MAX_GUESS_CENTS,
    REVEAL_FRAMES,
    REVEAL_FRAMES_MAX,
    VERDICTS,
    guess_basis_text,
    guess_categories,
    guess_direction_text,
    guess_question,
    guess_target,
    guess_target_from_rows,
    guess_verdict_text,
    not_offered_text,
    parse_guess,
    play_guess,
    reveal_steps,
    score_guess,
)
from compass.seed_synthetic import load_fixture, seed

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOLDEN = json.loads((FIXTURES / "golden_guess.json").read_text(encoding="utf-8"))
SCORE_KEYS = {"guess_cents", "actual_cents", "abs_error_cents", "rel_error_pct", "rel_error_text",
              "verdict", "direction"}


@pytest.fixture
def con(tmp_path):
    """Fresh database with T1-T7 (synthetic_oct.json): October full, November partial."""
    c = connect(tmp_path / "compass_guess.db")
    seed(c, load_fixture())
    yield c
    c.close()


def row(id_, cents, kind="expense", category="Coffee", merchant="Cafe", day="2026-10-05"):
    return LedgerRow(id_, day, kind, category, merchant, cents)


# ---------- golden scores (every row of the guide's table + band/rounding edges) ----------

@pytest.mark.parametrize("case", GOLDEN["scores"], ids=[c["name"] for c in GOLDEN["scores"]])
def test_golden_score(case):
    result = score_guess(case["guess"], case["actual_cents"])
    expected = case["expected"]
    assert set(result) == SCORE_KEYS
    assert result["actual_cents"] == case["actual_cents"]
    for key in ("guess_cents", "abs_error_cents", "rel_error_text", "verdict", "direction"):
        assert result[key] == expected[key], key
    assert guess_verdict_text(result) == expected["verdict_text"]


def test_acceptance_line_80_vs_143_yields_63():
    result = score_guess("$80", 14300)
    assert result["abs_error_cents"] == 6300
    assert result["rel_error_pct"] == Decimal("44.1")      # divides by the actual, not the guess (78.8%)
    assert result["verdict"] == "Way off" and result["direction"] == "under"


@pytest.mark.parametrize("text", ["$80", "80", "80.00", " $80.00 ", "+80"])
def test_guess_formats_all_parse_to_the_same_cents(text):
    assert parse_guess(text) == 8000


# ---------- invalid guesses: rejected with a friendly message, never clamped ----------

@pytest.mark.parametrize("case", GOLDEN["invalid"], ids=[c["name"] for c in GOLDEN["invalid"]])
def test_invalid_guess_rejected(case):
    with pytest.raises(ValueError) as error:
        score_guess(case["guess"], 3700)
    assert str(error.value) == case["error"]


@pytest.mark.parametrize("value", [80, 80.0, None, True, b"80", ["80"]])
def test_non_text_guess_rejected(value):
    with pytest.raises(ValueError) as error:
        parse_guess(value)
    assert str(error.value) == GUESS_HELP


def test_negative_gets_its_own_message():
    with pytest.raises(ValueError, match=GUESS_NEGATIVE):
        parse_guess("-5")


def test_zero_and_negative_zero_are_real_guesses():
    assert parse_guess("$0") == 0
    assert parse_guess("-0") == 0


def test_cap_is_inclusive():
    assert parse_guess("1000000") == MAX_GUESS_CENTS
    with pytest.raises(ValueError):
        parse_guess("1000000.01")


@pytest.mark.parametrize("actual", [-1, -1500, 37.0, "3700", None, True])
def test_bad_actual_rejected_before_scoring(actual):
    with pytest.raises(ValueError, match="actual_cents"):
        score_guess("$30", actual)


def test_bad_actual_checked_before_bad_guess():
    with pytest.raises(ValueError, match="actual_cents"):
        score_guess("abc", -1500)


# ---------- math properties ----------

@pytest.mark.parametrize("actual", [1, 7, 999, 3700, 14300, 123457])
@pytest.mark.parametrize("guess", [0, 1, 500, 3700, 8000, 20000])
def test_errors_match_hand_formula_over_a_grid(guess, actual):
    text = f"{guess // 100}.{guess % 100:02d}"
    result = score_guess(text, actual)
    assert result["guess_cents"] == guess
    assert result["abs_error_cents"] == abs(guess - actual)
    expected_pct = (Decimal(abs(guess - actual)) * 100 / actual).quantize(Decimal("0.1"), "ROUND_HALF_UP")
    assert result["rel_error_pct"] == expected_pct
    assert result["verdict"] in VERDICTS[:3]


def test_all_money_fields_are_int_and_pct_is_decimal():
    result = score_guess("$30", 3700)
    for key in ("guess_cents", "actual_cents", "abs_error_cents"):
        assert type(result[key]) is int
    assert type(result["rel_error_pct"]) is Decimal


def test_zero_actual_has_no_percentage():
    result = score_guess("$0", 0)
    assert result["rel_error_pct"] is None and result["verdict"] == "n/a"
    assert result["direction"] == "exact" and result["abs_error_cents"] == 0


# ---------- reveal animation frames ----------

def test_reveal_steps_october():
    steps = reveal_steps(3700)
    assert len(steps) == REVEAL_FRAMES
    assert steps[0] == 185 and steps[-1] == 3700        # "$1.85" ... "$37.00", as in the guide
    assert steps == sorted(steps)


@pytest.mark.parametrize("actual", [0, 1, 19, 3700, 14300, 999_999, MAX_GUESS_CENTS])
@pytest.mark.parametrize("n", [1, 3, 20, REVEAL_FRAMES_MAX])
def test_reveal_last_frame_is_exact(actual, n):
    steps = reveal_steps(actual, n)
    assert len(steps) == n and steps[-1] == actual
    assert steps == sorted(steps) and all(type(v) is int for v in steps)


@pytest.mark.parametrize("args", [(-1,), (37.0,), (3700, 0), (3700, REVEAL_FRAMES_MAX + 1), (3700, True)])
def test_reveal_bad_input_rejected(args):
    with pytest.raises(ValueError):
        reveal_steps(*args)


# ---------- targets: what is playable, and what the actual is made of ----------

@pytest.mark.parametrize("case", GOLDEN["targets"], ids=[c["name"] for c in GOLDEN["targets"]])
def test_golden_target(con, case):
    target = guess_target(con, case["month"], case["category"])
    for key, value in case["expected"].items():
        assert target[key] == value, key


def test_september_is_playable_when_imported(tmp_path):
    c = connect(tmp_path / "sep_oct.db")
    seed(c, load_fixture())
    seed(c, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    target = guess_target(c, "2026-09")
    c.close()
    assert target["status"] == "ok"
    assert target["actual_cents"] == 550 + 2000 + 6000           # S4 payroll is income, not spending
    assert target["evidence_ids"] == ["S1", "S2", "S3"] and target["excluded_ids"] == ["S4"]


def test_net_refund_month_is_not_offered(tmp_path):
    fixture = copy.deepcopy(load_fixture())
    for t in fixture["transactions"]:
        if t["id"] == "T3":                                       # synthetic test copy only
            t["predicted_type"], t["predicted_category"] = "transfer", "Transfer"
    c = connect(tmp_path / "net_refund.db")
    seed(c, fixture)
    target = guess_target(c, "2026-10")
    c.close()
    assert target["status"] == "not_offered" and target["reason"] == "net_refund"
    assert target["actual_cents"] == -(1500 - 575 - 625) == -300       # T1 + T2 minus the T4 refund
    assert "Refunds outweighed purchases in October 2026 ($3.00)" in not_offered_text(target)


def test_full_month_with_no_rows_is_a_zero_game():
    target = guess_target_from_rows([], "full")
    assert target["status"] == "ok" and target["actual_cents"] == 0 and target["evidence_ids"] == []


@pytest.mark.parametrize("status,reason", [("missing", "no_data"), ("partial", "partial_month"),
                                           ("unknown", "no_coverage"), ("anything else", "no_coverage")])
def test_only_full_months_are_offered(status, reason):
    rows = [row("A", -1000)]
    target = guess_target_from_rows(rows, status)
    assert target == {"status": "not_offered", "reason": reason, "scope": "month", "category": None}


def test_unknown_rows_are_excluded_not_counted():
    rows = [row("A", -1000), row("B", -5000, kind="unknown"), row("C", -700, kind="transfer")]
    target = guess_target_from_rows(rows, "full")
    assert target["actual_cents"] == 1000
    assert target["evidence_ids"] == ["A"] and target["excluded_ids"] == ["B", "C"]


def test_bad_category_rejected():
    with pytest.raises(ValueError):
        guess_target_from_rows([], "full", "  ")


def test_guess_categories(con):
    assert guess_categories(ledger(con, "2026-10-01", "2026-11-01")) == ["Coffee", "Shopping"]


def test_november_row_never_in_october_evidence(con):
    assert "T7" not in guess_target(con, "2026-10")["evidence_ids"]


# ---------- reconciliation: the reveal equals the X-Ray total ----------

def test_actual_reconciles_to_evidence_and_xray(con):
    target = guess_target(con, "2026-10")
    rows = {r.id: r for r in ledger(con, "2026-10-01", "2026-11-01")}
    assert spending_cents([rows[i] for i in target["evidence_ids"]]) == target["actual_cents"]
    data = overview.build_overview(con, "2026-10")
    spend = next(t for t in xray.overview_targets(data) if t["key"] == "spending")
    panel = xray.build_xray(con, spend)
    assert panel["state"] == "ready"
    assert panel["reconciliation"]["sum_included_cents"] == target["actual_cents"] == data["spending_cents"]


@pytest.mark.parametrize("category", ["Coffee", "Shopping"])
def test_category_actual_matches_xray_category_total(con, category):
    target = guess_target(con, "2026-10", category)
    data = overview.build_overview(con, "2026-10")
    cat = next(t for t in xray.overview_targets(data) if t["key"] == f"category:{category}")
    assert xray.build_xray(con, cat)["reconciliation"]["sum_included_cents"] == target["actual_cents"]


def test_correction_changes_the_next_actual_not_the_source(con):
    before = guess_target(con, "2026-10")["actual_cents"]
    correct_classification(con, "T3", "transfer", "Transfer")            # user says T3 wasn't spending
    after = guess_target(con, "2026-10")
    assert before == 3700 and after["actual_cents"] == 3700 - 4000 < 0     # now a net-refund month
    assert after["status"] == "not_offered"
    assert con.execute("SELECT amount_cents FROM transactions WHERE id = 'T3'").fetchone()[0] == -4000


# ---------- play_guess and text ----------

def test_play_guess_carries_the_evidence(con):
    result = play_guess(guess_target(con, "2026-10"), "$30")
    assert result["abs_error_cents"] == 700 and result["verdict"] == "Close"
    assert result["evidence_ids"] == ["T1", "T2", "T3", "T4"] and result["excluded_ids"] == ["T5", "T6"]
    assert result["month"] == "2026-10"


def test_play_guess_refuses_unplayable_target(con):
    with pytest.raises(ValueError, match="isn't offered"):
        play_guess(guess_target(con, "2026-11"), "$30")


def test_texts(con):
    target = guess_target(con, "2026-10")
    assert guess_question(target) == "How much did October 2026 cost you?"
    assert guess_question(guess_target(con, "2026-10", "Coffee")) == "How much did Coffee cost you in October 2026?"
    result = play_guess(target, "$30")
    assert guess_direction_text(result) == "You guessed $30.00 - you underestimated by $7.00."
    assert guess_direction_text(play_guess(target, "37")) == "You guessed $37.00 - exactly right."
    assert guess_direction_text(play_guess(target, "50")) == "You guessed $50.00 - you overestimated by $13.00."
    assert guess_basis_text(result) == ("Based on 3 purchases and 1 refund in October 2026; "
                                        "2 transfer/income/unknown rows left out.")
    assert not_offered_text(guess_target(con, "2026-11")).startswith("November 2026 isn't complete")
    assert not_offered_text(guess_target(con, "2026-12")).startswith("There's no imported data for December 2026")


def test_text_never_hedges(con):
    result = play_guess(guess_target(con, "2026-10"), "$30")
    text = " ".join([guess_verdict_text(result), guess_direction_text(result), guess_basis_text(result)]).lower()
    assert "about" not in text and "approximately" not in text and "~" not in text


# ---------- determinism ----------

def test_same_result_on_two_runs(con):
    first = json.dumps(play_guess(guess_target(con, "2026-10"), "$30"), sort_keys=True, default=str)
    second = json.dumps(play_guess(guess_target(con, "2026-10"), "$30"), sort_keys=True, default=str)
    assert first == second


def test_score_guess_is_pure():
    first, second = score_guess("$80", 14300), score_guess("$80", 14300)
    assert first == second and first is not second
