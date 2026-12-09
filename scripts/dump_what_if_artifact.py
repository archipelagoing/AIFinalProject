# scripts/dump_what_if_artifact.py
#
# Ticket CMP-1119-D2-03 (Gate 3): write the JSON evidence artifact for the PR.
#
# WHAT IT DOES
#   1. Builds a throwaway SQLite database in a temp folder (your real data is never touched).
#   2. Seeds T1-T7 (synthetic_oct.json) and reads October with analytics.ledger().
#   3. Runs what_if for every case in golden_what_if.json, and every invalid input.
#   4. Writes one JSON file: each result (with its sentence, label and evidence rows),
#      each rejected input with its message, and PASS/FAIL against the golden values.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_what_if_artifact.py (NEW file)
#   Not imported by app or tests - a tool for the developer only.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_what_if_artifact.py                    -> artifacts/ticket10_what_if.json
#   python scripts/dump_what_if_artifact.py --out my_file.json
#   Exit code 0 = matches golden; 1 = mismatch (details in the file).

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compass.analytics import ledger  # noqa: E402
from compass.db import connect  # noqa: E402
from compass.scenarios import (  # noqa: E402
    DISCLAIMER, what_if, what_if_amount_text, what_if_basis_text, what_if_label, what_if_sentence,
)
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

GOLDEN_PATH = ROOT / "tests" / "python" / "fixtures" / "golden_what_if.json"
MONEY_KEYS = ("average_cents", "based_on", "gross_cents", "change_cents", "evidence_ids")


def has_float(value) -> bool:
    """True if any value inside a result is a float (money must be int cents)."""
    if isinstance(value, dict):
        return any(has_float(v) for v in value.values())
    if isinstance(value, list):
        return any(has_float(v) for v in value)
    return type(value) is float


def run_case(rows, by_id, case) -> dict:
    result = what_if(rows, **case["input"])
    expected = case["expected"]
    entry = {"name": case["name"], "input": case["input"], "result": result}
    problems = []
    if result["status"] != expected["status"]:
        problems.append(f"status {result['status']} != {expected['status']}")
    if result["status"] == "ok":
        entry["shown"] = {"label": what_if_label(result), "amount": what_if_amount_text(result),
                          "basis": what_if_basis_text(result), "sentence": what_if_sentence(result)}
        entry["evidence_rows"] = [{"id": i, "date": by_id[i].posted_date, "merchant": by_id[i].merchant,
                                   "category": by_id[i].category, "amount_cents": by_id[i].amount_cents}
                                  for i in result["evidence_ids"]]
        problems += [f"{k}: {result.get(k)} != {expected.get(k)}" for k in MONEY_KEYS if result.get(k) != expected.get(k)]
        if entry["shown"]["label"] != expected["label"] or entry["shown"]["amount"] != expected["amount_text"]:
            problems.append("label/amount text mismatch")
        if -sum(r["amount_cents"] for r in entry["evidence_rows"]) != result["gross_cents"]:
            problems.append("evidence rows do not add up to gross_cents")
        if result["change_cents"] != result["k"] * result["average_cents"] * result["weeks"]:
            problems.append("change_cents != k * average_cents * weeks")
    entry["check"] = "PASS" if not problems else "FAIL"
    entry["problems"] = problems
    return entry


def run_invalid(rows, case) -> dict:
    try:
        what_if(rows, **case["input"])
        message, ok = None, False
    except ValueError as error:
        message, ok = str(error), str(error) == case["error"]
    return {"name": case["name"], "input": case["input"], "error": message,
            "check": "PASS" if ok else "FAIL"}


def build() -> dict:
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        con = connect(Path(folder) / "what_if_artifact.db")
        try:
            seed(con, load_fixture())
            rows = ledger(con, golden["period"]["start"], golden["period"]["end"])
        finally:
            con.close()
    by_id = {r.id: r for r in rows}
    cases = [run_case(rows, by_id, c) for c in golden["cases"]]
    invalid = [run_invalid(rows, c) for c in golden["invalid"]]
    checks = {
        "golden_cases": "PASS" if all(c["check"] == "PASS" for c in cases) else "FAIL",
        "invalid_inputs_rejected": "PASS" if all(c["check"] == "PASS" for c in invalid) else "FAIL",
        "disclaimer_on_every_result": "PASS" if all(c["result"]["disclaimer"] == DISCLAIMER for c in cases) else "FAIL",
        "no_float_in_results": "PASS" if not any(has_float(c["result"]) for c in cases) else "FAIL",
    }
    return {"ticket": "CMP-1119-D2-03", "title": "What If? tool and scenario widget",
            "fixture": golden["fixture"], "period": golden["period"],
            "formula": "change_cents = k * average_cents * weeks (average = gross purchases / count, half-up)",
            "checks": checks, "cases": cases, "invalid": invalid}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "artifacts" / "ticket10_what_if.json"))
    out = Path(parser.parse_args().out)
    first, second = build(), build()
    report = dict(first)
    report["checks"]["same_output_on_two_runs"] = "PASS" if first == second else "FAIL"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for name, value in report["checks"].items():
        print(f"{value}  {name}")
    print(f"wrote {out}")
    return 0 if all(v == "PASS" for v in report["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
