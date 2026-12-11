# scripts/dump_wrapped_artifact.py
#
# Ticket CMP-1119-D2-05 (Gate 3 exit): write the JSON evidence artifact for the PR.
#
# WHAT IT DOES
#   1. For every case in tests/python/fixtures/wrapped_golden.json: builds a throwaway SQLite
#      database in a temp folder (your real data is never touched), seeds T1-T7 + S1-S4, applies
#      the case's correction SQL, runs the metric and compares it with the hand-worked value.
#   2. Expected values come ONLY from the golden file; actual values come from compass/wrapped.py.
#   3. Adds the full Wrapped metrics for September, October and November (with status), so the
#      reviewer can see every number in one place.
#   4. Writes one JSON file with PASS/FAIL per case and the totals.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_wrapped_artifact.py (NEW file)
#   Not imported by app or tests - a tool for the developer only.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_wrapped_artifact.py                    -> artifacts/ticket13_wrapped.json
#   python scripts/dump_wrapped_artifact.py --out my_file.json
#   Exit code 0 = every case passes; 1 = at least one mismatch (details in the file).

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compass import wrapped  # noqa: E402
from compass.analytics import LedgerRow  # noqa: E402
from compass.db import connect  # noqa: E402
from compass.evidence import data_version  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
GOLDEN_PATH = FIXTURES / "wrapped_golden.json"


def build_db(path: Path):
    con = connect(path)
    seed(con, load_fixture())
    seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    return con


def rows_of(raw):
    return [LedgerRow(i, d, k, cat, m, cents) for i, d, k, cat, m, cents in raw]


def jsonish(value):
    if isinstance(value, (tuple, list)):
        return [jsonish(v) for v in value]
    if isinstance(value, dict):
        return {k: jsonish(v) for k, v in value.items()}
    return value


def run_case(case: dict, folder: Path):
    db = None
    if "month" in case or "months" in case or "setup_sql" in case:
        db = build_db(folder / f"case_{case['id']}.db")
    try:
        for sql in case.get("setup_sql", []):
            db.execute(sql)
        op = case["op"]
        if op == "chart_scale":
            return jsonish(wrapped.chart_scale(case["values"]))
        if op == "mom_change":
            if "months" in case:
                return jsonish(wrapped.mom_for_months(db, *case["months"]))
            prev_status, curr_status = case["statuses"]
            return jsonish(wrapped.mom_change(rows_of(case["prev_rows"]), rows_of(case["curr_rows"]),
                                              prev_status, curr_status))
        rows = rows_of(case["rows"]) if "rows" in case else wrapped.month_rows(db, case["month"])[0]
        fn = {"category_shares": wrapped.category_shares, "longest_streak": wrapped.longest_streak,
              "top_merchants": wrapped.top_merchants, "refund_summary": wrapped.refund_summary,
              "spending_total": wrapped.spending_total}[op]
        return jsonish(fn(rows))
    finally:
        if db is not None:
            db.close()


def git_head() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "artifacts" / "ticket13_wrapped.json"))
    args = parser.parse_args()

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for case in golden["cases"]:
            try:
                actual = run_case(case, folder)
                error = None
            except Exception as exc:  # recorded as a FAIL, never hidden
                actual, error = None, f"{type(exc).__name__}: {exc}"
            results.append({
                "id": case["id"], "name": case["name"], "author": case["author"], "op": case["op"],
                "expected": case["expected"], "actual": actual, "error": error,
                "result": "PASS" if error is None and actual == case["expected"] else "FAIL",
                "math": case["math"],
            })
        con = build_db(folder / "metrics.db")
        months = {
            "2026-09": wrapped.wrapped_metrics(con, "2026-09"),
            "2026-10": wrapped.wrapped_metrics(con, "2026-10", prev_month="2026-09"),
            "2026-11": wrapped.wrapped_metrics(con, "2026-11", prev_month="2026-10"),
        }
        version = data_version(con)
        con.close()

    passed = sum(r["result"] == "PASS" for r in results)
    artifact = {
        "ticket": "CMP-1119-D2-05 - Wrapped metrics tests (Gate 3 exit)",
        "acceptance": "100% of golden arithmetic cases pass.",
        "git_head": git_head(),
        "fixtures": ["synthetic_oct.json", "synthetic_sep.json", "wrapped_golden.json"],
        "data_version": version,
        "rules_version": wrapped.RULES_VERSION,
        "summary": {
            "cases": len(results), "passed": passed, "failed": len(results) - passed,
            "pass_rate": f"{passed}/{len(results)}",
            "by_author": dict(sorted(Counter(r["author"] for r in results).items())),
            "by_op": dict(sorted(Counter(r["op"] for r in results).items())),
            "result": "PASS" if passed == len(results) else "FAIL",
        },
        "cases": results,
        "month_metrics": months,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{artifact['summary']['pass_rate']} cases PASS -> {out}")
    for r in results:
        if r["result"] != "PASS":
            print(f"  FAIL {r['id']:03d} {r['name']}: expected {r['expected']} actual {r['actual']} {r['error'] or ''}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
