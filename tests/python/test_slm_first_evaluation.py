import json
from pathlib import Path

import pytest

from compass import slm_conversation
from compass.questions import Request


def test_evaluation_manifest_defines_locked_flow_and_thresholds():
    path = Path("model/slm_first_evaluation.json")
    data = json.loads(path.read_text())
    assert data["locked_flow"] == ["user_request", "slm_decision", "tool_call", "tool_result", "slm_response", "claim_validator"]
    assert data["thresholds"]["unsupported_numeric_claim_rate"] == 0.0
    assert data["thresholds"]["evidence_grounding_rate"] == 1.0


class FakeConversation(slm_conversation.LocalSLMConversation):
    def __init__(self, output):
        super().__init__(object(), object(), "tuned-test:v1", [])
        self.output = output

    def _generate_json(self, system, payload):
        return self.output


def test_tuned_identity_and_validated_tool_trace_are_recorded():
    request = Request("get_income", "2026-05")
    conversation = FakeConversation({"tool": "get_income", "month": "2026-05", "category": None, "limit": 5})
    assert conversation.route("income in May", request) == request
    conversation.handoff_tool_result(request, {"amount_cents": 370000}, ("row-1",))
    assert conversation.trace[-1]["model_identity"]["adapter_revision"] == "tuned-test:v1"
    assert conversation.trace[-1]["evidence_ids"] == ["row-1"]


def test_base_or_canned_tool_decision_is_rejected():
    request = Request("get_income", "2026-05")
    conversation = FakeConversation({"tool": "get_expenses", "month": "2026-05", "category": None, "limit": 5})
    with pytest.raises(slm_conversation.SLMConversationError, match="changed"):
        conversation.route("income in May", request)
