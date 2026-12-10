"""Audit Gate 3 D3-02 specialization coverage and split isolation."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main() -> int:
    dataset_path = ROOT / "training/artifacts/g2d3_sft.jsonl"
    manifest_path = ROOT / "training/artifacts/g2d3_sft_split_manifest.json"
    rows = [json.loads(line) for line in dataset_path.read_text().splitlines() if line.strip()]
    manifest = json.loads(manifest_path.read_text())
    by_id = {row["id"]: row for row in rows}
    split_ids = {name: set(ids) for name, ids in manifest["splits"].items()}
    all_ids = set(by_id)
    report = {
        "dataset": str(dataset_path),
        "counts": {name: len(ids) for name, ids in split_ids.items()},
        "synthetic_only": all(row.get("source") == "synthetic-template" for row in rows),
        "approved_tool_traces": all(row["assistant"]["tool_trace"]["tool"] == row["assistant"]["intent"] for row in rows),
        "uncertainty_coverage": sorted({row["assistant"]["uncertain"] for row in rows}) == [False, True],
        "tone_coverage": sorted({row["assistant"]["tone"] for row in rows}),
        "split_union_matches_dataset": set().union(*split_ids.values()) == all_ids,
        "split_intersections": {f"{left}:{right}": len(split_ids[left] & split_ids[right]) for left in split_ids for right in split_ids if left < right},
        "heldout_ids_are_not_training_ids": not (split_ids["train"] & (split_ids["validation"] | split_ids["test"])),
        "correction_dialogue": False,
        "context_use": False,
        "tuned_model_heldout_evaluation": "pending",
        "failure_examples_and_error_taxonomy": "pending tuned-model evaluation",
    }
    report["passed_static_audit"] = all([
        report["synthetic_only"], report["approved_tool_traces"], report["uncertainty_coverage"],
        report["split_union_matches_dataset"], report["heldout_ids_are_not_training_ids"],
        all(value == 0 for value in report["split_intersections"].values()),
    ])
    output = ROOT / "training/artifacts/g3d3_specialization_audit.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
