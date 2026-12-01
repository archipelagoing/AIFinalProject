# scripts/dump_xray_artifact.py
#
# Ticket CMP-1114-D2-02: write the PR evidence artifact for the Financial X-Ray.
#   1. every golden case from tests/python/fixtures/golden_xray.json, with PASS/FAIL
#   2. the X-Ray of EVERY amount on the overview card, for every month in the fixture
#   3. the handled failure states: reconciliation mismatch, missing evidence, stale result
# Each case runs on its own fresh synthetic database (T1-T7), so cases can't affect each other.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_xray_artifact.py                 -> artifacts/ticket7_xray.json
#   python scripts/dump_xray_artifact.py --out some.json
# Exit code 0 = every check PASS, 1 = at least one FAIL.

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compass import overview, xray  # noqa: E402
from compass.db import connect, correct_classification  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

GOLDEN = ROOT / "tests" / "python" / "fixtures" / "golden_xray.json"
DEFAULT_OUT = ROOT / "artifacts" / "ticket7_xray.json"


def fresh(tmp: Path, name: str):
    con = connect(tmp / f"{name}.db")
    seed(con, load_fixture())
    return con


def targets(con, month: str) -> dict:
    return {t["key"]: t for t in xray.overview_targets(overview.build_overview(con, month))}


def golden_case(tmp: Path, case: dict) -> dict:
    con = fresh(tmp, case["id"])
    try:
        for fix in case["corrections"]:
            correct_classification(con, fix["transaction_id"], fix["type"], fix["category"])
        got = xray.build_xray(con, targets(con, case["month"])[case["target"]])
        exp = case["expected"]
        actual = None if got["state"] != "ready" else {
            "headline_cents": got["headline_cents"],
            "reconciliation_text": got["reconciliation"]["text"],
            "included": [[r["id"], r["display_cents"], r["corrected"]] for r in got["included"]],
            "excluded": [[r["id"], r["reason"], r["reason_text"]] for r in got["excluded"]],
            "excluded_text": got["excluded_text"],
            "coverage_status": got["coverage"]["status"],
            "coverage_text": got["coverage"]["text"],
        }
        return {"name": case["id"], "expected": exp, "actual": actual,
                "status": "PASS" if actual == exp else "FAIL", "xray": got}
    finally:
        con.close()


def every_card_amount(tmp: Path) -> list[dict]:
    con = fresh(tmp, "every_amount")
    try:
        out = []
        for month in overview.available_months(con):
            for target in xray.overview_targets(overview.build_overview(con, month)):
                got = xray.build_xray(con, target)
                ok = got["state"] == "ready" and \
                    got["reconciliation"]["sum_included_cents"] == target["headline_cents"]
                out.append({"name": f"{month} {target['key']}", "status": "PASS" if ok else "FAIL",
                            "headline_cents": target["headline_cents"], "xray": got})
        return out
    finally:
        con.close()


def failure_states(tmp: Path) -> list[dict]:
    out = []
    con = fresh(tmp, "mismatch")
    try:
        got = xray.build_xray(con, dict(targets(con, "2026-10")["spending"], headline_cents=3800))
        out.append({"name": "headline_mismatch_blocks_panel", "expected_state": "error",
                    "status": "PASS" if got["state"] == "error" and not got["included"] else "FAIL",
                    "xray": got})
        got = xray.build_xray(con, dict(targets(con, "2026-10")["spending"], result_id="res_000000000000"))
        out.append({"name": "missing_evidence_is_error", "expected_state": "error",
                    "status": "PASS" if got["state"] == "error" else "FAIL", "xray": got})
    finally:
        con.close()
    con = fresh(tmp, "stale")
    try:
        old = targets(con, "2026-10")["category:Shopping"]
        correct_classification(con, "T3", "expense", "Gifts")
        got = xray.build_xray(con, old)
        out.append({"name": "correction_after_result_is_stale", "expected_state": "stale",
                    "status": "PASS" if got["state"] == "stale" and not got["included"] else "FAIL",
                    "xray": got})
    finally:
        con.close()
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write the ticket 7 Financial X-Ray artifact.")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        report = {
            "ticket": "CMP-1114-D2-02 Financial X-Ray panel",
            "data": "synthetic T1-T7 fixture (tests/python/fixtures/synthetic_oct.json)",
            "golden_cases": [golden_case(tmp, c) for c in golden["cases"]],
            "every_card_amount": every_card_amount(tmp),
            "failure_states": failure_states(tmp),
        }
    checks = report["golden_cases"] + report["every_card_amount"] + report["failure_states"]
    report["summary"] = {"checks": len(checks),
                         "passed": sum(c["status"] == "PASS" for c in checks),
                         "failed": [c["name"] for c in checks if c["status"] != "PASS"]}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out}: {report['summary']['passed']}/{report['summary']['checks']} PASS")
    return 0 if not report["summary"]["failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
