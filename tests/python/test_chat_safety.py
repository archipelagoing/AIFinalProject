import pytest

from compass.chat_safety import classify_error


@pytest.mark.parametrize("error,code", [
    (ValueError("Unsupported tool."), "invalid_tool"),
    (ValueError("That month has no imported activity."), "unavailable_data"),
    (ValueError("Choose an exact category present in this month."), "unavailable_data"),
    (ValueError("The answer is uncertain."), "uncertain"),
    (TimeoutError("Local router timed out."), "timeout"),
    (RuntimeError("unexpected local failure"), "runtime_failure"),
])
def test_chat_failures_map_to_non_fabricating_states(error, code):
    state = classify_error(error)
    assert state.code == code
    assert state.message


def test_timeout_is_retryable_without_claiming_a_result():
    state = classify_error(TimeoutError("timed out"))
    assert state.retryable is True
    assert "no financial answer" in state.message.casefold()
