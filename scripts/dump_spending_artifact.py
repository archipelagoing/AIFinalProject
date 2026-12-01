# scripts/dump_spending_artifact.py
#
# Ticket CMP-1112-D2-03 (Gate 1): write the JSON evidence artifact for the PR.
#
# WHAT IT DOES
#   1. Builds a throwaway SQLite database in a temp folder (your real data is never touched).
#   2. Seeds it with the synthetic T1-T7 fixture (ticket 2).
#   3. Runs every case in tests/python/fixtures/golden_spending.json through the real tools,
#      exactly as the model would call them (JSON in, dict out).
#   4. Writes one JSON file: for each case, the call, the full result, the expected values,
#      and PASS/FAIL per case. Plus explain_total for each result, to show evidence resolves.
#
#   The Definition of Done asks for "PR + test result + screenshot/JSON artifact"; this is
#   the JSON artifact. Attach the file it writes to the PR.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_spending_artifact.py (NEW file)
#   Uses:      compass/tools.py (handle_tool_call), compass/db.py, compass/seed_synthetic.py,
#              tests/python/fixtures/golden_spending.json
#   Not imported by app or tests - a tool for the developer only.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_spending_artifact.py                       -> artifacts/ticket4_spending.json
#   python scripts/dump_spending_artifact.py --out my_file.json    -> my_file.json
#   Exit code 0 = every golden case matched; 1 = at least one mismatch (details in the file).

from __future__ import annotations

import argparse
# Reads --out from the command line.

import json
import sys
import tempfile
# tempfile.TemporaryDirectory(): a folder that is deleted when the "with" block ends.

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# scripts/ -> repo root. Added to sys.path so "import compass" works when the script is
# run as "python scripts/dump_spending_artifact.py" (Python only adds scripts/ itself).
sys.path.insert(0, str(ROOT))

from compass.db import connect, correct_classification  # noqa: E402  (import after sys.path fix)
from compass.seed_synthetic import load_fixture, seed  # noqa: E402
from compass.tools import handle_tool_call  # noqa: E402

GOLDEN = ROOT / "tests" / "python" / "fixtures" / "golden_spending.json"
DEFAULT_OUT = ROOT / "artifacts" / "ticket4_spending.json"


def _actual(result: dict, key: str):
    """Pick the value the golden file compares: 'coverage_complete' lives inside coverage."""
    return result["coverage"]["complete"] if key == "coverage_complete" else result.get(key)


def run_case(case: dict, folder: Path) -> dict:
    """Run one golden case on its own fresh database and report what happened.

        run_case({"name": "06_net_cash_flow_october", "tool": "net_cash_flow", ...}, tmp)
            -> {"name": ..., "status": "PASS", "result": {...}, "explain_total": {...}, ...}

    A fresh database per case, because some cases apply corrections that must not
    leak into the next case.
    """
    con = connect(folder / f"{case['name']}.db")
    try:
        seed(con, load_fixture())
        for fix in case["corrections"]:
            correct_classification(con, fix["id"], fix["type"], fix["category"])
        result = handle_tool_call(con, case["tool"], json.dumps(case["args"]))
        if "error" in result:
            return {"name": case["name"], "status": "FAIL", "error": result}
        mismatches = {
            key: {"expected": want, "actual": _actual(result, key)}
            for key, want in case["expected"].items()
            if _actual(result, key) != want
        }
        receipts = handle_tool_call(con, "explain_total", json.dumps({"result_id": result["result_id"]}))
        # Empty results save no evidence (known ticket 3 limit), so explain_total may
        # return evidence_not_found for them; that is recorded, not hidden.
        return {
            "name": case["name"],
            "why": case["why"],
            "status": "PASS" if not mismatches else "FAIL",
            "corrections": case["corrections"],
            "call": {"tool": case["tool"], "args": case["args"]},
            "expected": case["expected"],
            "mismatches": mismatches,
            "result": result,
            "explain_total": receipts,
        }
    finally:
        con.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write the ticket 4 golden-case JSON artifact.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="where to write the JSON")
    out = parser.parse_args(argv).out

    cases = json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]
    with tempfile.TemporaryDirectory() as tmp:
        results = [run_case(c, Path(tmp)) for c in cases]

    passed = sum(r["status"] == "PASS" for r in results)
    artifact = {
        "ticket": "CMP-1112-D2-03 Core spending tool endpoints",
        "acceptance": "Exact cents match golden fixtures.",
        "data": "Synthetic T1-T7 fixture only (tests/python/fixtures/synthetic_oct.json). No real bank data.",
        "summary": {"cases": len(results), "passed": passed, "failed": len(results) - passed},
        "cases": results,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{passed}/{len(results)} golden cases passed -> {out}")
    for r in results:
        print(f"  {r['status']}  {r['name']}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
