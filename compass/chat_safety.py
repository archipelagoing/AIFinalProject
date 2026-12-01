"""Fail-closed user-facing states for the local chat flow."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SafetyState:
    code: str
    title: str
    message: str
    retryable: bool = False


STATES = {
    "invalid_tool": SafetyState("invalid_tool", "Request not executed", "This request does not match an approved financial tool. Please ask one supported question for one imported month, or try one of the examples."),
    "unavailable_data": SafetyState("unavailable_data", "More data is needed", "There is not enough imported evidence for that period or category. Import the missing statement or choose an imported month."),
    "uncertain": SafetyState("uncertain", "No reliable answer", "Compass cannot establish a reliable answer from the available evidence. It will not estimate or invent a result."),
    "timeout": SafetyState("timeout", "Local model took too long", "The local model did not finish. No financial answer was generated; your question is preserved. Try again or use deterministic routing.", True),
    "runtime_failure": SafetyState("runtime_failure", "Request could not be completed", "Compass hit a local processing error. No financial answer was generated; try again.", True),
}


def classify_error(error: BaseException) -> SafetyState:
    text = str(error).casefold()
    if "unsupported tool" in text or "supported tool" in text or "supported question" in text or "invalid" in text:
        return STATES["invalid_tool"]
    if "no imported activity" in text or "no imported" in text or "exact category" in text or "missing" in text:
        return STATES["unavailable_data"]
    if "uncertain" in text or "abstain" in text or "reliable" in text:
        return STATES["uncertain"]
    if isinstance(error, TimeoutError) or "timed out" in text or "timeout" in text:
        return STATES["timeout"]
    return STATES["runtime_failure"]
