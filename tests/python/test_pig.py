import pytest

from compass import pig


def test_pig_chat_lifecycle_and_partial_coverage():
    state = pig.transition("idle", "focus")
    assert state == "listening"
    state = pig.transition(state, "submit")
    assert state == "thinking"
    state = pig.transition(state, "success")
    assert state == "reveal"
    state = pig.transition(state, "partial")
    assert state == "supportive"
    assert "Coverage is unverified" in pig.MESSAGES[state]


def test_pig_error_and_reset_states():
    assert pig.transition("thinking", "failure") == "supportive"
    assert pig.transition("supportive", "reset") == "idle"
    with pytest.raises(ValueError, match="Unknown pig state"):
        pig.transition("sleeping", "submit")
    with pytest.raises(ValueError, match="not allowed"):
        pig.transition("idle", "success")
