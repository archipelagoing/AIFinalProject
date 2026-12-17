"""Single local-SLM conversation boundary.

The SLM chooses conversation actions and wording. It never supplies
authoritative financial values; callers execute validated deterministic tools
and pass structured results back through this boundary.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

from compass import slm_runtime
from compass.questions import Request, SUPPORTED_INTENTS

PROMPT_PATH = Path(__file__).resolve().parent.parent / "model" / "prompts" / "slm_orchestrator_v1.txt"


class SLMConversationError(RuntimeError):
    """The local conversational SLM is unavailable or returned invalid output."""


@dataclass
class LocalSLMConversation:
    model: Any
    tokenizer: Any
    adapter_revision: str
    trace: list[dict[str, Any]]

    @property
    def model_identity(self) -> dict[str, str]:
        return {"runtime": "direct-local-peft", "adapter_revision": self.adapter_revision,
                "prompt_revision": "slm_orchestrator_v1"}

    @classmethod
    def load(cls) -> "LocalSLMConversation":
        try:
            model, tokenizer = slm_runtime.load()
            status = slm_runtime.status()
        except slm_runtime.SLMRuntimeError as error:
            raise SLMConversationError(str(error)) from error
        return cls(model, tokenizer, status.adapter_revision, [])

    def _system_prompt(self) -> str:
        try:
            return PROMPT_PATH.read_text(encoding="utf-8")
        except OSError as error:
            raise SLMConversationError("The versioned SLM system prompt is unavailable.") from error

    def _generate_json(self, system: str, payload: dict[str, Any]) -> dict[str, Any]:
        prompt = self._system_prompt() + "\n" + system + "\nReturn one JSON object only.\n" + json.dumps(payload, separators=(",", ":"))
        try:
            content = slm_runtime.generate(prompt, model=self.model, tokenizer=self.tokenizer)
            result = json.loads(content)
        except (slm_runtime.SLMRuntimeError, json.JSONDecodeError, TypeError) as error:
            raise SLMConversationError("The local SLM returned invalid conversation output.") from error
        if not isinstance(result, dict):
            raise SLMConversationError("The local SLM returned an invalid conversation object.")
        return result

    def route(self, question: str, validated_request: Request) -> Request:
        self._validate_tool_call(validated_request)
        result = self._generate_json(
            "Choose one approved Compass tool. Do not calculate money. Preserve the validated request exactly.",
            {"question": question, "validated_request": asdict(validated_request),
             "allowed_tools": list(SUPPORTED_INTENTS)},
        )
        if result != asdict(validated_request):
            self._record(validated_request, "rejected", (), "model_changed_request")
            raise SLMConversationError("The local SLM changed the validated request.")
        self._record(validated_request, "validated", (), "tool_call_valid")
        return validated_request

    def _validate_tool_call(self, request: Request) -> None:
        if request.tool not in SUPPORTED_INTENTS:
            raise SLMConversationError("The requested tool is not approved.")
        if not isinstance(request.month, str) or not request.month:
            raise SLMConversationError("The tool month argument is invalid.")
        if request.category is not None and not isinstance(request.category, str):
            raise SLMConversationError("The tool category argument is invalid.")
        if type(request.limit) is not int or not 1 <= request.limit <= 20:
            raise SLMConversationError("The tool limit argument is invalid.")

    def _record(self, request: Request, result_status: str, evidence_ids: tuple[str, ...], validation: str) -> None:
        self.trace.append({"model_revision": self.adapter_revision, "tool": request.tool,
                           "model_identity": self.model_identity,
                           "arguments": asdict(request), "result_status": result_status,
                           "evidence_ids": list(evidence_ids), "validation": validation})

    def handoff_tool_result(self, request: Request, result: dict[str, Any], evidence_ids: tuple[str, ...] = ()) -> dict[str, Any]:
        """Accept only structured, evidence-labelled results for generation."""
        self._validate_tool_call(request)
        if not isinstance(result, dict) or any(not isinstance(item, str) for item in evidence_ids):
            self._record(request, "rejected", evidence_ids, "invalid_tool_result")
            raise SLMConversationError("The deterministic tool result is invalid.")
        self._record(request, "available", evidence_ids, "tool_result_valid")
        return result

    def validate_response(self, text: str, answer: Any, tool_outputs: tuple[Any, ...],
                          coverage: dict | None = None):
        """Run the shared numeric/evidence validator before model text is shown."""
        from compass import grounding
        result = grounding.ground(text, tool_outputs, coverage=coverage)
        if result.state != grounding.SOURCE_BACKED:
            self._record(answer.request, "rejected",
                         tuple(result.claims[0].evidence_ids if result.claims else ()),
                         f"grounding_{result.state}")
            raise SLMConversationError("The local SLM response failed financial grounding.")
        self._record(answer.request, "validated",
                     tuple(result.claims[0].evidence_ids if result.claims else ()),
                     "grounding_source_backed")
        return result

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
