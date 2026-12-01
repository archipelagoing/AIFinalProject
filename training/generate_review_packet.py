"""Create a human-review packet for Dev 2's financial-example audit."""

import json
from pathlib import Path

from training.pipeline import generate_examples, quality_report, split_examples


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "training" / "artifacts" / "g2d3_dev2_review_packet.json"


def main() -> None:
    examples = generate_examples(500)
    splits = split_examples(examples)
    report = quality_report(splits)
    sample = [row for rows in splits.values() for row in rows[:4]]
    packet = {
        "title": "Gate 2 Dev 3 SFT financial-example review",
        "status": "pending-human-review",
        "reviewer": "Dev 2",
        "instructions": [
            "Confirm each tool intent and argument is financially appropriate.",
            "Confirm tool traces never contain hand-authored monetary results.",
            "Confirm uncertainty/abstention language is nonjudgmental and does not invent motives.",
            "Record rejected IDs and reasons; do not edit examples silently.",
        ],
        "rubric": {
            "tool_and_arguments_correct": None,
            "deterministic_numbers_only": None,
            "leakage_boundary_respected": None,
            "tone_and_uncertainty_safe": None,
        },
        "sample_examples": sample,
        "automated_quality_report": report,
        "review_decision": None,
        "review_notes": "",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(packet, indent=2) + "\n", encoding="utf-8")
    print(f"wrote review packet to {OUTPUT}")


if __name__ == "__main__":
    main()
