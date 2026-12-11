"""Run a paired, held-out routing evaluation for Compass adapters.

The evaluator deliberately measures only the model's bounded routing output.
The deterministic request is the label and production's strict parser remains
the authority. No transaction rows, user statements, or monetary results are
sent to a model by this module.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Callable, Iterable

from compass.ollama import InvalidModelOutput, parse_model_output
from compass.questions import Request


@dataclass(frozen=True, slots=True)
class HeldOutCase:
    case_id: str
    question: str
    expected: Request


@dataclass(frozen=True, slots=True)
class CaseResult:
    case_id: str
    valid: bool
    exact_request: bool
    failure: str | None = None


def _request(value: dict) -> Request:
    return Request(**value)


def load_cases(path: Path) -> tuple[HeldOutCase, ...]:
    """Load a JSON fixture and reject malformed or duplicate case IDs."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("Held-out fixture must be a non-empty JSON list.")
    cases = tuple(HeldOutCase(item["case_id"], item["question"], _request(item["expected"]))
                  for item in raw)
    ids = [case.case_id for case in cases]
    if len(ids) != len(set(ids)) or any(not case.question.strip() for case in cases):
        raise ValueError("Held-out case IDs must be unique and questions non-empty.")
    return cases


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate_model(cases: Iterable[HeldOutCase], output_for: Callable[[HeldOutCase], str]) -> tuple[CaseResult, ...]:
    """Validate one model's outputs using the same parser as production."""
    results = []
    for case in cases:
        try:
            parsed = parse_model_output(output_for(case), case.expected)
        except (InvalidModelOutput, TypeError, ValueError) as error:
            results.append(CaseResult(case.case_id, False, False, str(error)))
        else:
            results.append(CaseResult(case.case_id, True, parsed == case.expected))
    return tuple(results)


def _metrics(results: tuple[CaseResult, ...]) -> dict[str, int | float]:
    total = len(results)
    valid = sum(result.valid for result in results)
    exact = sum(result.exact_request for result in results)
    return {
        "cases": total,
        "valid_schema": valid,
        "exact_request": exact,
        "valid_schema_rate": round(valid / total, 4) if total else 0.0,
        "exact_request_rate": round(exact / total, 4) if total else 0.0,
    }


def paired_report(cases_path: Path, base_output_path: Path, tuned_output_path: Path) -> dict:
    """Build a JSON-serializable paired report from synthetic output captures."""
    cases = load_cases(cases_path)
    base_outputs = json.loads(base_output_path.read_text(encoding="utf-8"))
    tuned_outputs = json.loads(tuned_output_path.read_text(encoding="utf-8"))
    if not isinstance(base_outputs, dict) or not isinstance(tuned_outputs, dict):
        raise ValueError("Model output captures must be JSON objects keyed by case ID.")
    expected_ids = {case.case_id for case in cases}
    if set(base_outputs) != expected_ids or set(tuned_outputs) != expected_ids:
        raise ValueError("Base and tuned captures must contain exactly the held-out case IDs.")

    base = evaluate_model(cases, lambda case: base_outputs[case.case_id])
    tuned = evaluate_model(cases, lambda case: tuned_outputs[case.case_id])
    paired_failures = []
    for case, base_result, tuned_result in zip(cases, base, tuned):
        if not base_result.valid or not tuned_result.valid:
            paired_failures.append({
                "case_id": case.case_id,
                "question": case.question,
                "expected": asdict(case.expected),
                "base": asdict(base_result),
                "tuned": asdict(tuned_result),
            })

    return {
        "ticket": "CMP-1121-D4-01",
        "evaluation": "interim paired held-out routing",
        "generated_at": date.today().isoformat(),
        "data_policy": {
            "synthetic_only": True,
            "held_out_by_case": True,
            "user_statements_used": False,
            "transaction_rows_sent_to_model": False,
            "arithmetic_source_of_truth": "deterministic Compass tools",
        },
        "protocol": {
            "same_cases": True,
            "case_count": len(cases),
            "base_capture_sha256": _digest(base_output_path),
            "tuned_capture_sha256": _digest(tuned_output_path),
            "validator": "compass.ollama.parse_model_output",
            "metric_definition": "valid_schema and exact_request require production parser acceptance",
        },
        "models": {
            "base": {"identity": "fixture/base-routing-v0", "outputs": "recorded synthetic capture"},
            "tuned": {"identity": "fixture/tuned-routing-v0", "outputs": "recorded synthetic capture"},
        },
        "metrics": {"base": _metrics(base), "tuned": _metrics(tuned)},
        "paired_failure_examples": paired_failures,
        "limitations": [
            "This is an interim routing evaluation over recorded synthetic outputs, not a claim of live Ollama quality.",
            "Latency, memory, narration quality, and human ratings are not measured here.",
        ],
    }

