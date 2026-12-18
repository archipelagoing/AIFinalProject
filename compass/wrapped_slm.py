"""Structured Wrapped insight metadata for local-SLM narration."""
from __future__ import annotations

from typing import Any

CARD_KEYS = ("estimate", "reveal", "income_sources", "category_award",
             "largest_expense", "daily_heatmap", "coverage_narration")


def card_metadata(card: str, summary) -> dict[str, Any]:
    """Return labels/metrics/evidence only; never pass transaction rows to the SLM."""
    if card not in CARD_KEYS:
        raise ValueError("Unsupported Wrapped card")
    evidence = tuple(str(row.id) for row in summary.rows)
    metrics: dict[str, Any] = {"row_count": len(summary.rows), "excluded_count": len(summary.excluded_rows)}
    if card == "reveal":
        metrics.update({"has_income": bool(summary.income_rows), "has_expenses": bool(summary.expense_rows)})
    elif card == "income_sources":
        metrics["source_count"] = len(summary.income_rows)
    elif card in {"category_award", "largest_expense"}:
        metrics["eligible_rows"] = len(summary.expense_rows)
    elif card == "daily_heatmap":
        metrics["active_day_count"] = len({row.posted_date for row in summary.expense_rows})
    return {"card_key": card, "title": card.replace("_", " ").title(),
            "metrics": metrics, "evidence_ids": evidence,
            "coverage": "partial" if summary.excluded_rows else "full"}
