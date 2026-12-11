# scripts/dump_awards_artifact.py
#
# Ticket CMP-1119-D2-04 (Gate 3): write the JSON evidence artifact for the PR.
#
# WHAT IT DOES
#   1. Builds a throwaway SQLite database in a temp folder (your real data is never touched).
#   2. Seeds T1-T7 (synthetic_oct.json) and S1-S4 (synthetic_sep.json).
#   3. Runs the awards for every month in golden_awards.json and compares them with the golden
#      values (picked, skipped with reasons, not eligible, card text).
#   4. Checks every awarded card: named metric, value re-derived from its evidence rows, evidence
#      ids that resolve; Category King against the overview / X-Ray category total.
#   5. Saves the October awards and reads them back (ids, evidence rows); runs twice for determinism.
#   6. Writes one JSON file with every result and PASS/FAIL per check.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_awards_artifact.py (NEW file)
#   Not imported by app or tests - a tool for the developer only.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_awards_artifact.py                    -> artifacts/ticket12_awards.json
#   python scripts/dump_awards_artifact.py --out my_file.json
#   Exit code 0 = every check passes; 1 = a mismatch (details in the file).

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compass import overview, xray  # noqa: E402
from compass.awards import (  # noqa: E402
    CATEGORY_KING, awards_for_month, cards, run_to_json, save_awards, saved_awards, value_from_evidence,
)
from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
GOLDEN_PATH = FIXTURES / "golden_awards.json"
FIXED_TIME = "2026-12-10T00:00:00+00:00"
PICK_KEYS = ("name", "winner", "winner_kind", "metric", "value", "evidence_ids")


def build_db(folder: Path, with_september: bool):
    con = connect(folder / ("awards_sep.db" if with_september else "awards.db"))
    seed(con, load_fixture())
    if with_september:
        seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    return con


def check_month(con, case: dict) -> dict:
    run = awards_for_month(con, case["month"])
    got = run_to_json(run)
    ok = got["status"] == case["status"]
    if ok and run.status != "ok":
        ok = got["reason"] == case["reason"]
    elif ok:
        ok = ([{k: p[k] for k in PICK_KEYS} for p in got["picked"]]
              == [{k: p[k] for k in PICK_KEYS} for p in case["picked"]]
              and [(c["value_text"], c["sentence"]) for c in got["cards"]]
              == [(p["value_text"], p["sentence"]) for p in case["picked"]]
              and [{"name": s["name"], "winner": s["winner"], "value": s["value"],
                    "evidence_ids": s["evidence_ids"], "reason": s["reason"]} for s in got["skipped"]]
              == case["skipped"]
              and got["not_eligible"] == case["not_eligible"])
    return {"name": case["name"], "result": got, "pass": ok}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "artifacts" / "ticket12_awards.json"))
    args = parser.parse_args()
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        plain, with_sep = build_db(folder, False), build_db(folder, True)
        try:
            months = [check_month(with_sep if c["seed_september"] else plain, c) for c in golden["months"]]

            checks = {}
            checks["golden_months_match"] = all(m["pass"] for m in months)

            evidence_ok = True
            for month in ("2026-09", "2026-10"):
                run = awards_for_month(with_sep, month)
                ids = {r.id for r in run.rows}
                for a in run.picked:
                    evidence_ok &= bool(a.metric) and bool(a.evidence_ids) and set(a.evidence_ids) <= ids
                    evidence_ok &= value_from_evidence(a, run.rows) == a.value
            checks["every_card_has_metric_value_and_resolving_evidence"] = evidence_ok

            run = awards_for_month(with_sep, "2026-10")
            king = next(s.award for s in run.skipped if s.award.name == CATEGORY_KING)
            data = overview.build_overview(with_sep, "2026-10")
            target = next(t for t in xray.overview_targets(data) if t["key"] == f"category:{king.winner}")
            xray_sum = xray.build_xray(with_sep, target)["reconciliation"]["sum_included_cents"]
            checks["category_king_equals_overview_and_xray_total"] = (
                king.value == target["headline_cents"] == xray_sum)

            first = json.dumps(run_to_json(awards_for_month(with_sep, "2026-10")), sort_keys=True)
            second = json.dumps(run_to_json(awards_for_month(with_sep, "2026-10")), sort_keys=True)
            checks["same_data_same_awards"] = first == second

            ids_a = save_awards(with_sep, run, created_at=FIXED_TIME)
            ids_b = save_awards(with_sep, run, created_at=FIXED_TIME)
            saved = saved_awards(with_sep, "2026-10")
            evidence_rows = with_sep.execute(
                "SELECT owner_id, transaction_id FROM evidence WHERE owner_type = 'insight' "
                "ORDER BY owner_id, transaction_id").fetchall()
            checks["save_is_idempotent_and_evidence_resolves"] = (
                ids_a == ids_b and len(saved) == len(run.picked)
                and sorted(t for _, t in evidence_rows) == sorted(i for a in run.picked for i in a.evidence_ids))

            nov = awards_for_month(plain, "2026-11")
            checks["partial_month_not_offered_and_not_saved"] = (
                nov.status == "not_offered" and save_awards(plain, nov) == [])

            out = {
                "ticket": "CMP-1119-D2-04 Money Awards generator",
                "fixtures": ["synthetic_oct.json", "synthetic_sep.json", "golden_awards.json"],
                "checks": {k: "PASS" if v else "FAIL" for k, v in checks.items()},
                "months": months,
                "october_cards": cards(run),
                "october_saved": [{"id": s["id"], "name": s["name"], "evidence_ids": s["evidence_ids"]}
                                  for s in saved],
                "october_saved_evidence_rows": [list(r) for r in evidence_rows],
            }
        finally:
            plain.close()
            with_sep.close()

    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for name, verdict in out["checks"].items():
        print(f"{verdict}  {name}")
    print(f"wrote {path}")
    return 0 if all(v == "PASS" for v in out["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
