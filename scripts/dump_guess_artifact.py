# scripts/dump_guess_artifact.py
#
# Ticket CMP-1119-D2-02 (Gate 3): write the JSON evidence artifact for the PR.
#
# WHAT IT DOES
#   1. Builds a throwaway SQLite database in a temp folder (your real data is never touched).
#   2. Seeds T1-T7 (synthetic_oct.json).
#   3. Scores every guess in golden_guess.json, tries every invalid guess, and builds every
#      month/category target (playable or not).
#   4. Checks the October reveal against the Financial X-Ray total and the evidence rows.
#   5. Writes one JSON file with every result and PASS/FAIL against the golden values.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_guess_artifact.py (NEW file)
#   Not imported by app or tests - a tool for the developer only.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_guess_artifact.py                    -> artifacts/ticket11_guess.json
#   python scripts/dump_guess_artifact.py --out my_file.json
#   Exit code 0 = matches golden; 1 = mismatch (details in the file).

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compass import overview, xray  # noqa: E402
from compass.analytics import ledger  # noqa: E402
from compass.db import connect  # noqa: E402
from compass.money import spending_cents  # noqa: E402
from compass.scenarios import (  # noqa: E402
    guess_basis_text, guess_direction_text, guess_target, guess_verdict_text, not_offered_text,
    play_guess, reveal_steps, score_guess,
)
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

GOLDEN_PATH = ROOT / "tests" / "python" / "fixtures" / "golden_guess.json"
SCORE_KEYS = ("guess_cents", "abs_error_cents", "rel_error_text", "verdict", "direction")


def jsonable(result: dict) -> dict:
    """rel_error_pct is a Decimal in Python; write it as text ('44.1') so nothing becomes a float."""
    out = dict(result)
    if out.get("rel_error_pct") is not None:
        out["rel_error_pct"] = str(out["rel_error_pct"])
    return out


def has_float(value) -> bool:
    if isinstance(value, dict):
        return any(has_float(v) for v in value.values())
    if isinstance(value, list):
        return any(has_float(v) for v in value)
    return type(value) is float


def run_score(case) -> dict:
    result = score_guess(case["guess"], case["actual_cents"])
    expected = case["expected"]
    problems = [f"{k}: {result[k]} != {expected[k]}" for k in SCORE_KEYS if result[k] != expected[k]]
    if guess_verdict_text(result) != expected["verdict_text"]:
        problems.append("verdict text mismatch")
    if result["abs_error_cents"] != abs(result["guess_cents"] - result["actual_cents"]):
        problems.append("abs_error_cents != |guess - actual|")
    return {"name": case["name"], "guess": case["guess"], "actual_cents": case["actual_cents"],
            "result": jsonable(result), "shown": guess_verdict_text(result),
            "check": "PASS" if not problems else "FAIL", "problems": problems}


def run_invalid(case) -> dict:
    try:
        score_guess(case["guess"], 3700)
        message, ok = None, False
    except ValueError as error:
        message, ok = str(error), str(error) == case["error"]
    return {"name": case["name"], "guess": case["guess"], "error": message,
            "check": "PASS" if ok else "FAIL"}


def run_target(con, case) -> dict:
    target = guess_target(con, case["month"], case["category"])
    problems = [f"{k}: {target.get(k)} != {v}" for k, v in case["expected"].items() if target.get(k) != v]
    entry = {"name": case["name"], "target": target, "check": "PASS" if not problems else "FAIL",
             "problems": problems}
    if target["status"] != "ok":
        entry["shown"] = not_offered_text(target)
    return entry


def xray_check(con) -> dict:
    """October: the reveal's final value == evidence rows re-summed == X-Ray spending total."""
    target = guess_target(con, "2026-10")
    result = play_guess(target, "$30")
    rows = {r.id: r for r in ledger(con, "2026-10-01", "2026-11-01")}
    evidence_sum = spending_cents([rows[i] for i in result["evidence_ids"]])
    data = overview.build_overview(con, "2026-10")
    spend = next(t for t in xray.overview_targets(data) if t["key"] == "spending")
    panel = xray.build_xray(con, spend)
    xray_sum = panel["reconciliation"]["sum_included_cents"] if panel["state"] == "ready" else None
    final_frame = reveal_steps(result["actual_cents"])[-1]
    ok = final_frame == result["actual_cents"] == evidence_sum == xray_sum == data["spending_cents"]
    return {"guess": "$30", "result": jsonable(result),
            "shown": [guess_verdict_text(result), guess_direction_text(result), guess_basis_text(result)],
            "reveal_frames": reveal_steps(result["actual_cents"]),
            "evidence_rows": [{"id": i, "date": rows[i].posted_date, "merchant": rows[i].merchant,
                               "kind": rows[i].kind, "amount_cents": rows[i].amount_cents}
                              for i in result["evidence_ids"]],
            "final_frame_cents": final_frame, "evidence_sum_cents": evidence_sum,
            "xray_total_cents": xray_sum, "overview_spending_cents": data["spending_cents"],
            "check": "PASS" if ok else "FAIL"}


def build() -> dict:
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    scores = [run_score(c) for c in golden["scores"]]
    invalid = [run_invalid(c) for c in golden["invalid"]]
    with tempfile.TemporaryDirectory() as folder:
        con = connect(Path(folder) / "guess_artifact.db")
        try:
            seed(con, load_fixture())
            targets = [run_target(con, c) for c in golden["targets"]]
            reconciliation = xray_check(con)
        finally:
            con.close()
    checks = {
        "acceptance_80_vs_143_yields_63": "PASS" if score_guess("$80", 14300)["abs_error_cents"] == 6300 else "FAIL",
        "golden_scores": "PASS" if all(c["check"] == "PASS" for c in scores) else "FAIL",
        "invalid_guesses_rejected": "PASS" if all(c["check"] == "PASS" for c in invalid) else "FAIL",
        "targets_and_playability": "PASS" if all(c["check"] == "PASS" for c in targets) else "FAIL",
        "reveal_equals_xray_total": reconciliation["check"],
        "no_float_in_results": "PASS" if not any(has_float(c["result"]) for c in scores) else "FAIL",
    }
    return {"ticket": "CMP-1119-D2-02", "title": "Guess the Damage engine and UI",
            "fixture": golden["fixture"],
            "formula": {"abs_error": "|guess - actual| (integer cents)",
                        "rel_error": "abs_error * 100 / actual, half-up to 0.1; actual = 0 -> n/a",
                        "verdict": "<= 10.0% Spot on, <= 25.0% Close, else Way off (on the rounded %)"},
            "checks": checks, "scores": scores, "invalid": invalid, "targets": targets,
            "october_reveal": reconciliation}


def main() -> int:
    parser = argparse.ArgumentParser(description="Write the ticket 11 evidence JSON.")
    parser.add_argument("--out", default=str(ROOT / "artifacts" / "ticket11_guess.json"))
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
