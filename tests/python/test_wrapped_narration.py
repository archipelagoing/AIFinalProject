import pytest

from compass.wrapped_narration import NarrationInput, safe_status, validate_claim, validate_input


def insight(**overrides):
    values = dict(card_key="top_merchant", title="Top merchant", metrics={"amount_cents": 14300, "rank": 1}, evidence_ids=("T1", "T2"), eligible=True, confidence="high", coverage="full")
    values.update(overrides)
    return NarrationInput(**values)


def test_all_seven_cards_are_allowed():
    for card in ("at_a_glance", "spending_shape", "top_merchant", "busiest_day", "trend", "award", "next_step"):
        validate_input(insight(card_key=card))


def test_missing_and_partial_copy_is_safe():
    assert safe_status(insight(eligible=False, coverage="missing"))
    assert safe_status(insight(coverage="partial", confidence="low"))


def test_missing_evidence_rejects_numeric_claims():
    with pytest.raises(ValueError):
        validate_claim("You spent 143 dollars.", insight(coverage="missing", evidence_ids=(), eligible=False))


def test_full_coverage_requires_evidence():
    with pytest.raises(ValueError):
        validate_input(insight(evidence_ids=()))
