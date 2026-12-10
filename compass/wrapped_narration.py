"""Safe contract and validator for model-generated Wrapped narration.

The model receives structured insight metadata only. Numeric facts and evidence
are supplied by deterministic tools and are never accepted from free-form text.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

CARD_KEYS = (
    "at_a_glance", "spending_shape", "top_merchant", "busiest_day",
    "trend", "award", "next_step",
)
ALLOWED_METRICS = {"amount_cents", "count", "share_bps", "rank", "date", "label"}


@dataclass(frozen=True)
class NarrationInput:
    card_key: str
    title: str
    metrics: dict[str, int | str]
    evidence_ids: tuple[str, ...]
    eligible: bool
    confidence: str
    coverage: str


def validate_input(insight: NarrationInput) -> None:
    if insight.card_key not in CARD_KEYS:
        raise ValueError("unsupported Wrapped card")
    if not insight.title or set(insight.metrics) - ALLOWED_METRICS:
        raise ValueError("invalid structured insight metadata")
    if any(not re.fullmatch(r"[A-Za-z0-9_.:-]+", evidence_id) for evidence_id in insight.evidence_ids):
        raise ValueError("invalid evidence ID")
    if insight.confidence not in {"high", "medium", "low"}:
        raise ValueError("invalid confidence")
    if insight.coverage not in {"full", "partial", "missing"}:
        raise ValueError("invalid coverage")
    if insight.coverage == "full" and not insight.evidence_ids:
        raise ValueError("full coverage requires evidence")


def safe_status(insight: NarrationInput) -> str | None:
    validate_input(insight)
    if not insight.eligible or insight.coverage == "missing":
        return "I don’t have enough verified activity to tell this part of the story yet."
    if insight.coverage == "partial" or insight.confidence == "low":
        return "This is based on partial activity, so treat it as a useful signal rather than a complete picture."
    return None


def validate_claim(claim: str, insight: NarrationInput) -> None:
    """Reject claims containing facts not present in the structured input."""
    validate_input(insight)
    if not isinstance(claim, str) or not claim.strip():
        raise ValueError("empty narration")
    forbidden = ("I calculated", "source row", "transaction description")
    if any(token.casefold() in claim.casefold() for token in forbidden):
        raise ValueError("narration exposes or invents unsupported source detail")
    if insight.coverage == "missing" and any(char.isdigit() for char in claim):
        raise ValueError("missing-evidence narration cannot contain numeric claims")
