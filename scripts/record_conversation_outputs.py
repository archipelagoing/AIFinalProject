"""Record the real tool outputs used by the conversation regression suite (ticket 14).

    python scripts/record_conversation_outputs.py          # rewrite the fixture
    python scripts/record_conversation_outputs.py --check  # exit 1 if it is out of date

Runs the real Compass tools on the synthetic fixtures (synthetic_oct.json +
synthetic_sep.json) in an in-memory database and writes
tests/python/fixtures/conversation_outputs.json. The regression cases in
conversation_cases.json point at these outputs by name, so the verifier is tested against
exactly what the tools return (result_id, evidence_ids and all), never hand-edited numbers.
test_claims.py re-runs RECORDINGS and fails if the file no longer matches the tools.

Synthetic data only; nothing leaves the machine.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compass import tools  # noqa: E402
from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
OUT = FIXTURES / "conversation_outputs.json"

OCT = ("2026-10-01", "2026-11-01")
SEP = ("2026-09-01", "2026-10-01")
AUG = ("2026-08-01", "2026-09-01")
NOV = ("2026-11-01", "2026-12-01")

# name -> (tool, positional args, keyword args). Order is the file order.
RECORDINGS = {
    "starbucks_oct": ("merchant_summary", OCT, {"merchant": "Starbucks"}),
    "amazon_oct": ("merchant_summary", OCT, {"merchant": "Amazon"}),
    "merchants_oct": ("merchant_summary", OCT, {}),
    "categories_oct": ("category_summary", OCT, {}),
    "cash_flow_oct": ("net_cash_flow", OCT, {}),
    "transactions_oct": ("get_transactions", OCT, {}),
    "coffee_sep_vs_oct": ("compare_periods", SEP + OCT, {"scope": "category", "name": "Coffee"}),
    "coffee_oct_vs_nov": ("compare_periods", OCT + NOV, {"scope": "category", "name": "Coffee"}),
    "all_aug_vs_sep": ("compare_periods", AUG + SEP, {}),
}


def seeded():
    con = connect(":memory:")
    seed(con, load_fixture())
    seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    return con


def record() -> dict:
    con = seeded()
    try:
        outputs = {}
        for name, (tool, args, kwargs) in RECORDINGS.items():
            result = getattr(tools, tool)(con, *args, **kwargs)
            outputs[name] = result.model_dump(mode="json")
        return {
            "version": 1,
            "note": ("Real tool outputs on synthetic_oct.json + synthetic_sep.json, written by "
                     "scripts/record_conversation_outputs.py. Do not edit by hand."),
            "recordings": {name: {"tool": tool, "args": list(args), "kwargs": kwargs}
                           for name, (tool, args, kwargs) in RECORDINGS.items()},
            "outputs": outputs,
        }
    finally:
        con.close()


def render(data: dict) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    text = render(record())
    if "--check" in argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print(f"{OUT.relative_to(ROOT)} is out of date; rerun without --check")
            return 1
        print(f"{OUT.relative_to(ROOT)} is up to date")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(RECORDINGS)} outputs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
