# scripts/dump_overview_artifact.py
#
# Ticket CMP-1112-D2-05 (Gate 1 exit): write the JSON evidence artifact for the PR.
#
# WHAT IT DOES
#   1. Builds a throwaway SQLite database in a temp folder (your real data is never touched).
#   2. Seeds it with the synthetic T1-T7 fixture (ticket 2).
#   3. Runs every case in tests/python/fixtures/golden_overview.json through
#      compass.overview.build_overview - the exact function the Streamlit card calls.
#   4. Writes one JSON file: for each case, the full card data, the expected values,
#      PASS/FAIL per case, and explain_total for the headline and every row, to show each
#      amount on the card opens real receipts.
#
#   The Definition of Done asks for "PR + test result + screenshot/JSON artifact"; this is
#   the JSON artifact. Attach it with the screenshots of the card.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_overview_artifact.py (NEW file)
#   Uses:      compass/overview.py, compass/tools.py (explain_total), compass/db.py,
#              compass/seed_synthetic.py, tests/python/fixtures/golden_overview.json
#   Not imported by the app or tests - a tool for the developer only.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_overview_artifact.py                     -> artifacts/ticket5_overview.json
#   python scripts/dump_overview_artifact.py --out my_file.json  -> my_file.json
#   Exit code 0 = every golden case matched; 1 = at least one mismatch (details in the file).

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# So "import compass" works when the script is run as "python scripts/...".

from compass import overview, tools  # noqa: E402
from compass.db import connect, correct_classification  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

GOLDEN = ROOT / "tests" / "python" / "fixtures" / "golden_overview.json"
DEFAULT_OUT = ROOT / "artifacts" / "ticket5_overview.json"


def actual_fields(data: dict) -> dict:
    """The card data reduced to the fields golden_overview.json lists."""
    return {
        "state": data["state"],
        "period_label": data["period"]["label"],
        "spending_cents": data["spending_cents"],
        "spending_label": data["spending_label"],
        "gross_expense_cents": data["gross_expense_cents"],
        "refunds_cents": data["refunds_cents"],
        "expense_count": data["expense_count"],
        "refund_count": data["refund_count"],
        "average_expense_cents": data["average_expense_cents"],
        "income_cents": data["cash_flow"]["income_cents"],
        "net_cents": data["cash_flow"]["net_cents"],
        "coverage_status": data["coverage"]["status"],
        "coverage_text": data["coverage"]["text"],
        "accounts": data["coverage"]["accounts"],
        "excluded": data["excluded"],
        "excluded_text": data["excluded_text"],
        "merchants": [{k: r[k] for k in ("merchant", "spending_cents", "expense_count",
                                         "refund_count", "average_expense_cents")}
                      for r in data["merchants"]],
        "categories": [{"category": r["category"], "spending_cents": r["spending_cents"]}
                       for r in data["categories"]],
    }


def explain(con, result_id: str | None) -> dict | None:
    """explain_total for one amount on the card, as plain JSON."""
    if result_id is None:
        return None
    try:
        return tools.explain_total(con, result_id).model_dump(mode="json")
    except tools.ToolError as exc:
        return exc.envelope
        # An empty month saves no evidence (known limit from ticket 3) -> evidence_not_found.


def run_case(tmp: Path, case: dict) -> dict:
    con = connect(tmp / f"{case['id']}.db")
    try:
        seed(con, load_fixture())
        for fix in case["corrections"]:
            correct_classification(con, fix["transaction_id"], fix["type"], fix["category"])
        data = overview.build_overview(con, case["month"])
        actual = actual_fields(data)
        mismatches = {k: {"expected": v, "actual": actual.get(k)}
                      for k, v in case["expected"].items() if actual.get(k) != v}
        return {
            "id": case["id"],
            "month": case["month"],
            "corrections": case["corrections"],
            "status": "PASS" if not mismatches else "FAIL",
            "mismatches": mismatches,
            "card_data": data,
            "x_ray": {
                "headline": explain(con, data["result_id"]),
                "net_cash_flow": explain(con, data["cash_flow"]["result_id"]),
                "merchants": {r["merchant"]: explain(con, r["result_id"]) for r in data["merchants"]},
                "categories": {r["category"]: explain(con, r["result_id"]) for r in data["categories"]},
            },
        }
    finally:
        con.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Write the ticket 5 overview JSON artifact.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    cases = json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]
    with tempfile.TemporaryDirectory() as tmp:
        results = [run_case(Path(tmp), case) for case in cases]
    passed = sum(r["status"] == "PASS" for r in results)
    artifact = {
        "ticket": "CMP-1112-D2-05",
        "acceptance": "Displays totals and coverage, not mocked numbers.",
        "source": "compass.overview.build_overview on the seeded synthetic T1-T7 database",
        "summary": f"{passed}/{len(results)} PASS",
        "cases": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    for r in results:
        print(f"{r['status']}  {r['id']}")
    print(f"{passed}/{len(results)} PASS -> {args.out}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
