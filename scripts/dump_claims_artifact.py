"""Write the ticket 14 evidence artifact: artifacts/ticket14_claims.json.

    python scripts/dump_claims_artifact.py

For every case in tests/python/fixtures/conversation_cases.json: the answer, the expected
result (from the JSON, worked out by hand), the actual result (from compass.claims.verify),
the text that would be displayed, and pass/fail. Plus totals, blocked-claim counts per kind,
and the repo state. sort_keys + indent so reruns produce the same file.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compass.claims import NO_EVIDENCE_TEXT, verify  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
OUT = ROOT / "artifacts" / "ticket14_claims.json"


def git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def main() -> int:
    cases_doc = json.loads((FIXTURES / "conversation_cases.json").read_text(encoding="utf-8"))
    recorded = json.loads((FIXTURES / "conversation_outputs.json").read_text(encoding="utf-8"))["outputs"]
    rows, blocked_kinds = [], Counter()
    for case in cases_doc["cases"]:
        outputs = [recorded[o] if isinstance(o, str) else o for o in case["outputs"]]
        result = verify(case["answer"], outputs)
        display = ("answer" if result.ok else
                   "no_evidence" if result.display_text == NO_EVIDENCE_TEXT else "fallback")
        actual = {"ok": result.ok, "unsupported": [c.text for c in result.unsupported],
                  "display": display}
        expected = {"ok": case["expected_ok"], "unsupported": case["expected_unsupported"],
                    "display": case["expected_display"]}
        blocked_kinds.update(c.kind for c in result.unsupported)
        rows.append({
            "id": case["id"], "name": case["name"], "author": case["author"],
            "answer": case["answer"],
            "outputs": [o if isinstance(o, str) else "<synthetic>" for o in case["outputs"]],
            "expected": expected, "actual": actual, "displayed_text": result.display_text,
            "pass": actual == expected,
        })
    passed = sum(r["pass"] for r in rows)
    by_author = Counter(r["author"] for r in rows)
    artifact = {
        "ticket": "CMP-1121-D2-03 Financial conversation regression (ticket 14)",
        "acceptance": "Unsupported numeric claims blocked.",
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "git_head": git("rev-parse", "--short", "HEAD"),
        "fixtures": ["synthetic_oct.json", "synthetic_sep.json", "conversation_outputs.json",
                     "conversation_cases.json"],
        "totals": {
            "cases": len(rows), "passed": passed, "failed": len(rows) - passed,
            "expected_blocked": sum(not r["expected"]["ok"] for r in rows),
            "actually_blocked": sum(not r["actual"]["ok"] for r in rows),
            "blocked_claims_by_kind": dict(sorted(blocked_kinds.items())),
            "cases_by_author": dict(sorted(by_author.items())),
            "guide_cases_1_to_11_passed": sum(r["pass"] for r in rows if r["id"] <= 11),
        },
        "cases": rows,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(artifact, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {passed}/{len(rows)} PASS")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
