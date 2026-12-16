"""Summarize the locked Gate 4 base/prompt-only/tuned evaluation."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "model/gate4"
CONDITIONS = ("base", "prompt_only", "tuned")


def wilson(successes: int, total: int) -> list[float] | None:
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    den = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / den
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total) / den
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def summarize(label: str) -> dict:
    rows = [json.loads(line) for line in (OUT / f"{label}_results.jsonl").read_text().splitlines() if line]
    total = len(rows)
    argument_rows = [row for row in rows if row["valid_arguments"] is not None]
    categories = {
        "parse_failure": sum(not row["parse_success"] for row in rows),
        "tool_mismatch": sum(not row["tool_match"] for row in rows),
        "argument_failure": sum(row["valid_arguments"] is False for row in rows),
        "clarification_failure": sum(not row["appropriate_clarification"] for row in rows),
        "numeric_invention": sum(row["possible_numeric_invention"] for row in rows),
    }
    metrics = {
        "tool_match_rate": sum(row["tool_match"] for row in rows) / total,
        "valid_argument_rate": sum(row["valid_arguments"] for row in argument_rows) / len(argument_rows),
        "groundedness_rate": sum(row["grounded"] for row in rows) / total,
        "abstention_rate": sum(row["appropriate_clarification"] for row in rows) / total,
        "mean_latency_seconds": sum(row["latency_seconds"] for row in rows) / total,
    }
    intervals = {
        "tool_match_rate": wilson(sum(row["tool_match"] for row in rows), total),
        "valid_argument_rate": wilson(sum(row["valid_arguments"] for row in argument_rows), len(argument_rows)),
        "groundedness_rate": wilson(sum(row["grounded"] for row in rows), total),
        "abstention_rate": wilson(sum(row["appropriate_clarification"] for row in rows), total),
    }
    return {"cases": total, "argument_cases": len(argument_rows), "metrics": metrics, "wilson_95": intervals, "failure_categories": categories}


def main() -> None:
    reports = {label: summarize(label) for label in CONDITIONS}
    base = reports["base"]["metrics"]
    comparison = {}
    for label in ("prompt_only", "tuned"):
        comparison[label] = {key: round(reports[label]["metrics"][key] - base[key], 6) for key in base}
    artifact = {
        "benchmark": "model/benchmark_test.jsonl",
        "lock": "model/gate4_benchmark_lock.json",
        "synthetic_data_only": True,
        "conditions": list(CONDITIONS),
        "reports": reports,
        "delta_vs_base": comparison,
        "scope": {
            "tone": "not measured; requires presentation-layer evaluation",
            "memory": "not measured; requires contextual-memory evaluation",
            "latency": "descriptive mean only; no latency interval computed",
        },
        "limitations": [
            "N=80 locked synthetic cases; argument validity uses the 40 tool-required cases.",
            "This benchmark measures routing and safe JSON behavior, not financial answer quality.",
            "No causal improvement is claimed where intervals and point estimates overlap.",
        ],
    }
    (OUT / "ablation_comparison.json").write_text(json.dumps(artifact, indent=2) + "\n")
    print(json.dumps(artifact, indent=2))


if __name__ == "__main__":
    main()
