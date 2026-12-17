"""Single local-SLM conversation boundary.

The SLM chooses conversation actions and wording. It never supplies
authoritative financial values; callers execute validated deterministic tools
and pass structured results back through this boundary.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from typing import Any

from compass import slm_runtime
from compass.questions import Request, SUPPORTED_INTENTS


class SLMConversationError(RuntimeError):
    """The local conversational SLM is unavailable or returned invalid output."""


@dataclass
class LocalSLMConversation:
    model: Any
    tokenizer: Any
    adapter_revision: str

    @classmethod
    def load(cls) -> "LocalSLMConversation":
        try:
            model, tokenizer = slm_runtime.load()
            status = slm_runtime.status()
        except slm_runtime.SLMRuntimeError as error:
            raise SLMConversationError(str(error)) from error
        return cls(model, tokenizer, status.adapter_revision)

    def _generate_json(self, system: str, payload: dict[str, Any]) -> dict[str, Any]:
        prompt = system + "\nReturn one JSON object only.\n" + json.dumps(payload, separators=(",", ":"))
        try:
            content = slm_runtime.generate(prompt, model=self.model, tokenizer=self.tokenizer)
            result = json.loads(content)
        except (slm_runtime.SLMRuntimeError, json.JSONDecodeError, TypeError) as error:
            raise SLMConversationError("The local SLM returned invalid conversation output.") from error
        if not isinstance(result, dict):
            raise SLMConversationError("The local SLM returned an invalid conversation object.")
        return result

    def route(self, question: str, validated_request: Request) -> Request:
        result = self._generate_json(
            "Choose one approved Compass tool. Do not calculate money. Preserve the validated request exactly.",
            {"question": question, "validated_request": asdict(validated_request),
             "allowed_tools": list(SUPPORTED_INTENTS)},
        )
        if result != asdict(validated_request):
            raise SLMConversationError("The local SLM changed the validated request.")
        return validated_request

    def narrate(self, request: Request, tool_result: dict[str, Any], tone: str) -> str:
        result = self._generate_json(
            "Write concise non-numeric narration for the verified tool result. Never add facts or amounts.",
            {"request": asdict(request), "verified_result": tool_result, "tone": tone},
        )
        wording = result.get("message")
        if not isinstance(wording, str) or not wording.strip() or any(char.isdigit() for char in wording):
            raise SLMConversationError("The local SLM produced unsupported narration.")
        return wording

    def explain(self, topic: str, verified_result: dict[str, Any], tone: str = "Clear") -> str:
        """Explain a verified scenario or card without authoring numeric facts."""
        result = self._generate_json(
            "Explain the verified Compass result in concise non-numeric language. Do not add amounts or advice.",
            {"topic": topic, "verified_result": verified_result, "tone": tone},
        )
        wording = result.get("message")
        if not isinstance(wording, str) or not wording.strip() or any(char.isdigit() for char in wording):
            raise SLMConversationError("The local SLM produced unsupported explanatory copy.")
        return wording

    def clarify(self, question: str) -> str:
        result = self._generate_json(
            "Ask one short clarification question. Do not calculate money or make a financial conclusion.",
            {"question": question},
        )
        wording = result.get("message")
        if not isinstance(wording, str) or not wording.strip() or any(char.isdigit() for char in wording):
            raise SLMConversationError("The local SLM produced unsupported clarification copy.")
        return wording
