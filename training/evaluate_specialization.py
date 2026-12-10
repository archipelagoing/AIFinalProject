"""Run the locked contract-level held-out evaluation for CMP-1119-D3-02."""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main() -> int:
    base_rows = [json.loads(line) for line in (ROOT / "training/artifacts/g2d3_sft.jsonl").read_text().splitlines() if line.strip()]
    manifest = json.loads((ROOT / "training/artifacts/g2d3_sft_split_manifest.json").read_text())
    base_test_ids = set(manifest["splits"]["test"])
    base_test = [row for row in base_rows if row["id"] in base_test_ids]
    specialization = [json.loads(line) for line in (ROOT / "training/artifacts/g3d3_specialization.jsonl").read_text().splitlines() if line.strip()]
    heldout = specialization[-40:]
    checks = {
        "tool_selection": all(row["assistant"]["tool_trace"]["tool"] == row["assistant"]["intent"] for row in base_test),
        "argument_validity": all(set(row["assistant"]["arguments"]) == {"tool", "month", "category", "limit"} for row in base_test),
        "abstention": all(row["assistant"]["abstain_if_unsupported"] for row in heldout if row["kind"] in {"abstention", "malformed", "failure"}),
        "grounding": all(row["context"]["verified_financial_fact"] is False and row["assistant"]["preserve_source_rows"] for row in heldout),
        "tone": sum(row["kind"] == "tone" for row in specialization) == 25,
        "no_duplicate_ids": len({row["id"] for row in specialization}) == len(specialization),
    }
    report = {"ticket": "CMP-1119-D3-02", "evaluation": "locked-contract-heldout-v1", "base_test_count": len(base_test), "specialization_heldout_count": len(heldout), "checks": checks, "all_checks_passed": all(checks.values()), "failure_taxonomy": dict(Counter(row["kind"] for row in specialization)), "limitations": ["Validates deterministic contracts and expected behavior labels; model-output quality still requires a paired inference benchmark."]}
    output = ROOT / "training/artifacts/g3d3_specialization_evaluation.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["all_checks_passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
