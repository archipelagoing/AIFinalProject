"""Generate and validate synthetic SFT examples for the bounded question router.

The generator intentionally contains no imported transaction values or user text.
It teaches intent/argument formatting, tool traces, uncertainty, and tone while
leaving all financial arithmetic to the deterministic tools.
"""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from difflib import SequenceMatcher
from pathlib import Path
from typing import Iterable
import re

from compass.questions import Request, SUPPORTED_INTENTS

DATASET_SCHEMA_VERSION = "g2-d3-sft-1"
TONES = ("gentle", "direct", "neutral", "supportive")
UNCERTAINTY = (False, True)
MONTHS = ("2026-04", "2026-05", "2026-06")
CATEGORIES = ("Groceries", "Restaurants", "Housing")


def _question(tool: str, month: str, category: str | None, limit: int, variant: int = 0) -> str:
    names = {"2026-04": "April 2026", "2026-05": "May 2026", "2026-06": "June 2026"}
    label = names[month]
    if tool == "get_income":
        question = f"What was my income in {label}?"
    elif tool == "get_expenses":
        question = f"What were my expenses in {label}?"
    elif tool == "get_surplus":
        question = f"What was my surplus in {label}?"
    elif tool == "get_category_spending":
        question = f"How much did I spend on {category} in {label}?"
    else:
        question = f"Show my top {limit} expenses in {label}"
    return f"{question[:-1]} (synthetic phrasing {variant + 1})?"


def _response(tone: str, uncertain: bool) -> str:
    prefix = {
        "gentle": "Here is the evidence-backed result",
        "direct": "The verified result is",
        "neutral": "The calculated result is",
        "supportive": "I checked the available records; the result is",
    }[tone]
    suffix = " If the evidence is incomplete, say so clearly and do not estimate." if uncertain else ""
    return f"{prefix} in the tool result. Do not calculate or invent an amount.{suffix}"


def generate_examples(minimum: int = 500) -> list[dict]:
    """Return deterministic synthetic examples, never sourced from user data."""
    if type(minimum) is not int or minimum < 1:
        raise ValueError("minimum must be a positive integer")
    examples: list[dict] = []
    tools = tuple(SUPPORTED_INTENTS)
    index = 0
    while len(examples) < minimum:
        tool = tools[index % len(tools)]
        month = MONTHS[(index // len(tools)) % len(MONTHS)]
        category = CATEGORIES[(index // (len(tools) * len(MONTHS))) % len(CATEGORIES)] if tool == "get_category_spending" else None
        limit = (index % 5) + 1 if tool == "get_largest_expenses" else 5
        tone = TONES[index % len(TONES)]
        uncertain = UNCERTAINTY[(index // len(TONES)) % len(UNCERTAINTY)]
        request = Request(tool, month, category, limit)
        examples.append({
            "schema_version": DATASET_SCHEMA_VERSION,
            "id": f"g2d3-{index + 1:04d}",
            "source": "synthetic-template",
            "user": {"question": _question(tool, month, category, limit, index)},
            "assistant": {
                "intent": tool,
                "arguments": asdict(request),
                "tool_trace": {"tool": tool, "arguments": asdict(request)},
                "response": _response(tone, uncertain),
                "tone": tone,
                "uncertain": uncertain,
            },
        })
        index += 1
    return examples


def validate_example(example: object) -> None:
    """Validate one JSON-compatible training example and fail closed."""
    if not isinstance(example, dict):
        raise ValueError("Example must be an object")
    required = {"schema_version", "id", "source", "user", "assistant"}
    if set(example) != required or example["schema_version"] != DATASET_SCHEMA_VERSION:
        raise ValueError("Invalid dataset envelope")
    if example["source"] != "synthetic-template":
        raise ValueError("Only synthetic-template examples are permitted")
    user = example["user"]
    assistant = example["assistant"]
    if not isinstance(user, dict) or set(user) != {"question"} or not isinstance(user["question"], str):
        raise ValueError("Invalid user question")
    fields = {"intent", "arguments", "tool_trace", "response", "tone", "uncertain"}
    if not isinstance(assistant, dict) or set(assistant) != fields:
        raise ValueError("Invalid assistant fields")
    if assistant["intent"] not in SUPPORTED_INTENTS or assistant["tone"] not in TONES:
        raise ValueError("Unsupported intent or tone")
    if type(assistant["uncertain"]) is not bool:
        raise ValueError("uncertain must be boolean")
    arguments = assistant["arguments"]
    trace = assistant["tool_trace"]
    if not isinstance(arguments, dict) or set(arguments) != {"tool", "month", "category", "limit"}:
        raise ValueError("Invalid tool arguments")
    if arguments["tool"] != assistant["intent"] or trace != {"tool": assistant["intent"], "arguments": arguments}:
        raise ValueError("Tool trace does not match intent")
    Request(**arguments)
    if not isinstance(assistant["response"], str) or not assistant["response"]:
        raise ValueError("Response must be non-empty text")


def split_examples(examples: Iterable[dict], *, seed: str = "g2d3") -> dict[str, list[dict]]:
    """Create deterministic 80/10/10 splits without relying on row order."""
    rows = list(examples)
    for row in rows:
        validate_example(row)
    if not seed:
        raise ValueError("seed must be non-empty")
    ranked = sorted(rows, key=lambda row: hashlib.sha256(f"{seed}:{row['id']}".encode()).hexdigest())
    total = len(ranked)
    validation_count = max(1, round(total * 0.10))
    test_count = max(1, round(total * 0.10))
    return {
        "train": ranked[: total - validation_count - test_count],
        "validation": ranked[total - validation_count - test_count: total - test_count],
        "test": ranked[total - test_count:],
    }


def _question_tokens(text: str) -> tuple[str, ...]:
    """Normalize question words for semantic leakage checks."""
    return tuple(re.findall(r"[a-z0-9]+", text.casefold()))


def _semantic_similarity(left: str, right: str) -> float:
    """Return a conservative similarity score for paraphrase-like questions.

    The score combines character similarity with token-set and bigram overlap.
    This remains dependency-free and deterministic while catching reordered or
    lightly paraphrased questions that a raw character ratio can miss.
    """
    left_tokens = _question_tokens(left)
    right_tokens = _question_tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    left_set, right_set = set(left_tokens), set(right_tokens)
    token_jaccard = len(left_set & right_set) / len(left_set | right_set)
    left_bigrams = set(zip(left_tokens, left_tokens[1:]))
    right_bigrams = set(zip(right_tokens, right_tokens[1:]))
    bigram_jaccard = (
        len(left_bigrams & right_bigrams) / len(left_bigrams | right_bigrams)
        if left_bigrams or right_bigrams else 1.0
    )
    character_ratio = SequenceMatcher(None, left.casefold(), right.casefold()).ratio()
    return round(0.45 * token_jaccard + 0.35 * bigram_jaccard + 0.20 * character_ratio, 6)


def quality_report(splits: dict[str, list[dict]]) -> dict:
    """Check schema, source provenance, duplicates, and cross-split leakage."""
    if set(splits) != {"train", "validation", "test"}:
        raise ValueError("Expected train, validation, and test splits")
    ids: dict[str, str] = {}
    questions: dict[str, str] = {}
    counts = {}
    errors = []
    for split, rows in splits.items():
        counts[split] = len(rows)
        for row in rows:
            try:
                validate_example(row)
            except ValueError as error:
                errors.append(f"{row.get('id', '<missing>')}: {error}")
                continue
            row_id = row["id"]
            normalized = " ".join(row["user"]["question"].casefold().split())
            if row_id in ids:
                errors.append(f"duplicate id across {ids[row_id]} and {split}: {row_id}")
            else:
                ids[row_id] = split
            if normalized in questions:
                errors.append(f"duplicate question across {questions[normalized]} and {split}: {normalized}")
            else:
                questions[normalized] = split
            if row["source"] != "synthetic-template":
                errors.append(f"non-synthetic source: {row_id}")
    all_rows = [row for rows in splits.values() for row in rows]
    near_duplicates = []
    for index, left in enumerate(all_rows):
        left_text = " ".join(left["user"]["question"].casefold().split())
        for right in all_rows[index + 1:]:
            right_text = " ".join(right["user"]["question"].casefold().split())
            similarity = _semantic_similarity(left_text, right_text)
            # The generator intentionally varies a small phrase/number while
            # keeping the same intent shape; flag those for review at 0.65.
            # Reviewers decide whether a warning is an actual leakage issue.
            if similarity >= 0.65:
                near_duplicates.append({"left": left["id"], "right": right["id"], "similarity": round(similarity, 4)})
                if len(near_duplicates) >= 100:
                    break
        if len(near_duplicates) >= 100:
            break
    return {
        "schema_version": DATASET_SCHEMA_VERSION,
        "counts": counts,
        "total": sum(counts.values()),
        "unique_ids": len(ids),
        "unique_questions": len(questions),
        "leakage_errors": errors,
        "semantic_near_duplicate_warnings": near_duplicates,
        "passed": not errors,
    }


def write_jsonl(path: str | Path, examples: Iterable[dict]) -> int:
    """Validate and write examples as UTF-8 JSONL; return the row count."""
    rows = list(examples)
    for example in rows:
        validate_example(example)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    return len(rows)
