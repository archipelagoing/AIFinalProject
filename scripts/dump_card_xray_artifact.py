"""Write the ticket 15 evidence artifact: artifacts/ticket15_card_xray.json.

    python scripts/dump_card_xray_artifact.py

Seeds the synthetic October + September fixtures into an in-memory database, saves the six
Wrapped metric cards and the Money Awards, opens the X-Ray of every card (compass.xray.explain)
and records: headline, rule, recomputed value, check text, included / excluded ids and pass/fail.
Then it breaks the Top category card's evidence on purpose and records that the card is hidden.
sort_keys + indent + a fixed created_at, so reruns produce the same file.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compass import awards, wrapped, xray  # noqa: E402
from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
OUT = ROOT / "artifacts" / "ticket15_card_xray.json"
MONTH = "2026-10"
FIXED_TIME = "2026-12-10T00:00:00+00:00"


def git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def summary(card_type: str, title: str, headline: str, x: dict) -> dict:
    check = x["check"] or {}
    return {
        "card_type": card_type, "title": title, "headline_text": headline,
        "owner_id": x["owner_id"], "rule": x["metric"]["rule"], "shown": x["metric"]["shown"],
        "recomputed": check.get("recomputed"), "check_text": check.get("text"),
        "state": x["state"], "hidden_reason": x["reason"],
        "groups": {g["label"]: {"ids": [r["id"] for r in g["rows"]], "total": g["total_text"]}
                   for g in x["groups"]},
        "excluded": [{"id": r["id"], "why": r["reason_text"]} for r in x["excluded"]],
        "corrections": x["corrections"],
        "pass": x["state"] == "ready" and bool(check.get("matches")),
    }


def main() -> int:
    logging.disable(logging.WARNING)          # the deliberate broken card logs a warning
    con = connect(":memory:")
    seed(con, load_fixture())
    seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    wrapped.save_wrapped_cards(con, MONTH, created_at=FIXED_TIME)
    awards.save_awards(con, awards.awards_for_month(con, MONTH), created_at=FIXED_TIME)

    cards = [summary("wrapped_card", c["title"], c["headline_text"], xray.explain(con, "insight", c["id"]))
             for c in wrapped.saved_wrapped_cards(con, MONTH)]
    cards += [summary("award", a["title"], f"{a['winner']} - {a['value_text']}",
                      xray.explain(con, "insight", a["id"]))
              for a in awards.saved_awards(con, MONTH)]
    not_offered = wrapped.cards_for_month(con, MONTH)["not_offered"]

    top = next(c for c in wrapped.saved_wrapped_cards(con, MONTH) if c["key"] == "top_category")
    con.execute("DELETE FROM evidence WHERE owner_id = ? AND transaction_id = 'T4' AND reason = 'numerator'",
                (top["id"],))
    broken = xray.explain(con, "insight", top["id"])
    broken_test = {"what": "deleted the T4 numerator evidence row of the Top category card",
                   "state": broken["state"], "hidden_reason": broken["reason"],
                   "hidden_text": broken["hidden_text"], "recomputed": broken["check"]["recomputed"],
                   "pass": broken["state"] == "hidden"}
    con.close()

    passed = sum(c["pass"] for c in cards)
    artifact = {
        "ticket": "CMP-1121-D2-01 Financial X-Ray for every Wrapped card (ticket 15)",
        "acceptance": "Seven-card source inspection works.",
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "git_head": git("rev-parse", "--short", "HEAD"),
        "fixtures": ["synthetic_oct.json", "synthetic_sep.json"],
        "month": MONTH,
        "seven_cards": "cards 1-6 = Wrapped metric cards, card 7 = Money Awards "
                       "(list pending Dev 4 / product confirmation)",
        "totals": {"inspected": len(cards), "passed": passed, "failed": len(cards) - passed,
                   "metric_cards": sum(c["card_type"] == "wrapped_card" for c in cards),
                   "award_cards": sum(c["card_type"] == "award" for c in cards),
                   "broken_evidence_card_hidden": broken_test["pass"]},
        "cards": cards,
        "not_offered": not_offered,
        "broken_evidence_test": broken_test,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(artifact, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    ok = passed == len(cards) and broken_test["pass"]
    print(f"wrote {OUT.relative_to(ROOT)}: {passed}/{len(cards)} cards PASS, "
          f"broken card hidden: {broken_test['pass']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
