# scripts/dump_compare_artifact.py
#
# Ticket CMP-1114-D2-01 (Gate 2): write the JSON artifact attached to the PR.
#
# WHAT IT DOES
#   Builds a fresh temporary database from the synthetic fixtures, runs every golden case in
#   tests/python/fixtures/golden_compare.json through the real tools (the model's path:
#   JSON in -> handle_tool_call -> dict out), compares each with its hand-worked expected
#   values, and writes artifacts/ticket6_compare.json:
#       {"summary": {"passed": 13, "failed": 0, ...},
#        "cases": [{"name", "tool", "args", "expected", "actual", "status": "PASS"|"FAIL",
#                   "result": <full tool result>, "x_ray": {...receipts for each total...}}]}
#   Every non-missing total also carries its explain_total receipts, so a reviewer can check
#   that each displayed number reconciles to source transactions without running anything.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_compare_artifact.py                 -> artifacts/ticket6_compare.json
#   python scripts/dump_compare_artifact.py --out some.json
# Exit code 1 if any case fails, so it can run in CI.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_compare_artifact.py (NEW file)
#   Uses:      compass/tools.py, compass/seed_synthetic.py, the golden + gym fixtures
#   Same pattern as scripts/dump_spending_artifact.py (ticket 4) and dump_overview_artifact.py (ticket 5).

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# Lets "import compass" work when the script is run directly from any folder.

from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402
from compass.tool_contracts import ToolError  # noqa: E402
from compass.tools import explain_total, handle_tool_call  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
GOLDEN = FIXTURES / "golden_compare.json"
GYM_FIXTURE = FIXTURES / "synthetic_gym_nov.json"
DEFAULT_OUT = ROOT / "artifacts" / "ticket6_compare.json"


def _receipts(con, result_id):
    """explain_total for one result, as plain JSON values.

    None when there is nothing to explain (source_result_id None). A comparison whose two
    periods are both empty saves no evidence (ticket 3 limit), so that shows the envelope.
    """
    if result_id is None:
        return None
    try:
        x = explain_total(con, result_id)
    except ToolError as exc:
        return exc.envelope
    return {"result_id": result_id, "evidence_ids": list(x.evidence_ids),
            "excluded": [e.model_dump(mode="json") for e in x.excluded],
            "included_sum_cents": x.included_sum_cents,
            "spending_cents_from_receipts": -x.included_sum_cents}


def _compare_actual(got):
    return {"a_total_cents": got["a"]["total_cents"], "b_total_cents": got["b"]["total_cents"],
            "a_status": got["a"]["status"], "b_status": got["b"]["status"],
            "delta_cents": got["delta_cents"], "pct_change": got["pct_change"],
            "warnings": got["warnings"],
            "a_evidence_ids": got["a"]["evidence_ids"], "b_evidence_ids": got["b"]["evidence_ids"]}


def _trend_actual(got):
    return {"series": [{k: p[k] for k in ("month", "total_cents", "status", "evidence_ids")}
                       for p in got["series"]],
            "warnings": got["warnings"]}


def run_case(tmp: Path, kind: str, case: dict) -> dict:
    """One case on its own fresh database, so cases can't affect each other."""
    con = connect(tmp / f"{case['name']}.db")
    try:
        seed(con, load_fixture())
        if case.get("extra_fixture") == "gym":
            seed(con, load_fixture(GYM_FIXTURE), allow_other_data=True)
        tool = "compare_periods" if kind == "compare" else "category_trend"
        got = handle_tool_call(con, tool, json.dumps(case["args"]))
        if "error" in got:
            actual, x_ray = got, None
        elif kind == "compare":
            actual = _compare_actual(got)
            x_ray = {"a": _receipts(con, got["a"]["source_result_id"]),
                     "b": _receipts(con, got["b"]["source_result_id"]),
                     "comparison": _receipts(con, got["result_id"])}
        else:
            actual = _trend_actual(got)
            x_ray = {p["month"]: _receipts(con, p["source_result_id"]) for p in got["series"]}
        return {"name": case["name"], "tool": tool, "why": case["why"], "args": case["args"],
                "expected": case["expected"], "actual": actual,
                "status": "PASS" if actual == case["expected"] else "FAIL",
                "result": got, "x_ray": x_ray}
    finally:
        con.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write the ticket 6 compare_periods artifact.")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)

    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        cases = ([run_case(tmp, "compare", c) for c in golden["compare_cases"]]
                 + [run_case(tmp, "trend", c) for c in golden["trend_cases"]])
    passed = sum(c["status"] == "PASS" for c in cases)
    out = {
        "ticket": "CMP-1114-D2-01",
        "acceptance": "Correct month delta and zero-denominator behavior.",
        "fixture": "synthetic_oct.json (T1-T7) + synthetic_gym_nov.json (T8) where noted; synthetic, not real bank data",
        "summary": {"passed": passed, "failed": len(cases) - passed, "total": len(cases)},
        "cases": cases,
    }
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{passed}/{len(cases)} PASS -> {path}")
    for c in cases:
        if c["status"] != "PASS":
            print(f"  FAIL {c['name']}: expected {c['expected']} got {c['actual']}")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
