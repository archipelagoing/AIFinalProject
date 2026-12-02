# scripts/dump_insights_artifact.py
#
# Ticket CMP-1119-D2-01 (Gate 3): write the JSON evidence artifact for the PR.
#
# WHAT IT DOES
#   1. Builds a throwaway SQLite database in a temp folder (your real data is never touched).
#   2. Seeds T1-T7 (synthetic_oct.json) and S1-S4 (synthetic_sep.json).
#   3. Runs wrapped_insights for October (September -> October) and saves the cards.
#   4. Writes one JSON file: the full run (candidates, cards, drops with reasons), the saved
#      insights rows with their evidence, and PASS/FAIL against golden_insights.json.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/scripts/dump_insights_artifact.py (NEW file)
#   Not imported by app or tests - a tool for the developer only.
#
# HOW TO RUN (from the repo root)
#   python scripts/dump_insights_artifact.py                    -> artifacts/ticket9_insights.json
#   python scripts/dump_insights_artifact.py --out my_file.json
#   Exit code 0 = matches golden; 1 = mismatch (details in the file).

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compass.db import connect  # noqa: E402
from compass.insights import run_to_json, save_insights, wrapped_insights  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
GOLDEN = FIXTURES / "golden_insights.json"
DEFAULT_OUT = ROOT / "artifacts" / "ticket9_insights.json"
CREATED_AT = "2026-12-02T00:00:00+00:00"   # fixed, so the artifact is byte-identical every run


def build(folder: Path) -> dict:
    con = connect(folder / "ticket9.db")
    try:
        seed(con, load_fixture())
        seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
        run = wrapped_insights(con, date(2026, 10, 1))
        ids = save_insights(con, run, created_at=CREATED_AT)
        saved = []
        for iid in ids:
            ins = con.execute("SELECT * FROM insights WHERE id = ?", (iid,)).fetchone()
            ev = con.execute("SELECT transaction_id, role FROM evidence WHERE owner_type = 'insight' "
                             "AND owner_id = ? ORDER BY transaction_id", (iid,)).fetchall()
            saved.append({"id": iid, "kind": ins["kind"], "period_start": ins["period_start"],
                          "period_end": ins["period_end"], "payload": json.loads(ins["payload_json"]),
                          "evidence": [dict(r) for r in ev]})
        return {"run": run_to_json(run), "saved_insights": saved}
    finally:
        con.close()


def check(result: dict, golden: dict) -> dict:
    run = result["run"]
    checks = {
        "cards": [{"rank": c["rank"], "kind": c["kind"], "entity": c["entity"], "score": c["score"],
                   "text": c["text"]} for c in run["cards"]] == golden["cards"],
        "dropped": [{"entity": d["entity"], "reason": d["reason"]} for d in run["dropped"]] == golden["dropped"],
        "saved_insights": len(result["saved_insights"]) == golden["saved"]["insights"],
        "evidence_rows": sum(len(s["evidence"]) for s in result["saved_insights"]) == golden["saved"]["evidence_rows"],
    }
    return {name: "PASS" if ok else "FAIL" for name, ok in checks.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write the ticket 9 insights JSON artifact.")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        result = build(Path(tmp))
    result["checks"] = check(result, json.loads(GOLDEN.read_text(encoding="utf-8")))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    for name, verdict in result["checks"].items():
        print(f"  {verdict}  {name}")
    return 0 if all(v == "PASS" for v in result["checks"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
