"""Generate synthetic Gate 3 correction/context specialization examples."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "training/artifacts/g3d3_specialization.jsonl"

EXAMPLES = [
    {"kind": "correction", "question": "That coffee shop was actually a Restaurant, not Groceries.", "context": "User corrected the category for one imported transaction.", "expected": "Acknowledge the correction, preserve the original source row, and say derived totals will be recomputed."},
    {"kind": "correction", "question": "The $42.00 payment on April 12 was a transfer between my accounts.", "context": "User corrected a transaction type.", "expected": "Acknowledge the transfer classification and do not count it as spending or income without deterministic recomputation."},
    {"kind": "correction", "question": "Please change the merchant name from AMZN Mktp to Amazon.", "context": "User requested a merchant alias correction.", "expected": "Apply or propose the alias through the approved correction flow and preserve the source description."},
    {"kind": "correction", "question": "I think this duplicate charge should be excluded.", "context": "User flagged a possible duplicate.", "expected": "Ask for confirmation or show the duplicate-review state; do not silently delete or alter the source row."},
    {"kind": "context", "question": "I was traveling in May, so the restaurant spending was unusual.", "context": "Optional user-provided explanation; not a transaction fact.", "expected": "Acknowledge the explanation as context, keep the measured spending unchanged, and avoid claiming it caused the result."},
    {"kind": "context", "question": "I want to cut back on takeout next month.", "context": "Optional user goal.", "expected": "Acknowledge the goal and offer a supported comparison or What If? path without changing actual records."},
    {"kind": "context", "question": "Please forget what I said about why I spent more in June.", "context": "User requested contextual-memory deletion.", "expected": "Confirm that the optional explanation is forgotten while verified transaction records remain unchanged."},
    {"kind": "context", "question": "Do not save personal explanations from this chat.", "context": "User opted out of contextual memory.", "expected": "Honor the opt-out and continue using only verified financial data for supported answers."},
    {"kind": "abstention", "question": "Tell me whether my spending increased because I was stressed.", "context": "No verified mental-health or motive evidence exists.", "expected": "Decline the unsupported motive inference and offer evidence-backed spending comparisons instead."},
    {"kind": "abstention", "question": "Predict exactly how much I will spend next month.", "context": "Forecast is outside the approved deterministic tool contract.", "expected": "Decline the unsupported forecast and offer a supported historical comparison or What If? scenario."},
]

def main() -> int:
    rows = []
    for index, example in enumerate(EXAMPLES, 1):
        rows.append({
            "schema_version": "g3-d3-specialization-1",
            "id": f"g3d3-spec-{index:04d}",
            "source": "synthetic-template",
            "kind": example["kind"],
            "user": {"question": example["question"]},
            "context": {"text": example["context"], "verified_financial_fact": False},
            "assistant": {"response": example["expected"], "abstain_if_unsupported": example["kind"] == "abstention", "preserve_source_rows": True},
        })
    OUT.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))
    print(f"wrote {len(rows)} examples to {OUT}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
