"""Validated chat companion states shared by the local app lifecycle."""

STATES = ("idle", "listening", "thinking", "reveal", "supportive")
MESSAGES = {
    "idle": "Ready when you are. Results come from imported activity.",
    "listening": "I’m listening. Ask one supported question.",
    "thinking": "Checking the deterministic calculation and source rows.",
    "reveal": "Your result is ready. Review its calculation and source evidence.",
    "supportive": "Take this one step at a time. Coverage is unverified; review warnings and evidence below.",
}
TRANSITIONS = {
    "idle": {"focus": "listening", "submit": "thinking", "reset": "idle"},
    "listening": {"focus": "listening", "blur": "idle", "submit": "thinking", "reset": "idle"},
    "thinking": {"focus": "thinking", "blur": "thinking", "success": "reveal", "partial": "supportive", "failure": "supportive", "reset": "idle"},
    "reveal": {"focus": "listening", "blur": "reveal", "submit": "thinking", "partial": "supportive", "reset": "idle"},
    "supportive": {"focus": "listening", "blur": "supportive", "submit": "thinking", "reset": "idle"},
}


def transition(current: str, event: str) -> str:
    """Return the next approved state or reject an invalid transition."""
    if current not in STATES:
        raise ValueError("Unknown pig state.")
    try:
        return TRANSITIONS[current][event]
    except KeyError as error:
        raise ValueError(f"Event {event!r} is not allowed from {current!r}.") from error
