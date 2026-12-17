"""Ticket 21 - CMP-1126-D2-05: the two dashboard numbers no other results file holds.

  python scripts/release_checks/run_release_checks.py     writes docs/data/release_checks.json
  --out DIR      write under DIR/docs (default: this repo)

grounding  grounds every recorded conversation case (tickets 14 and 17), then verifies the text the
           user would see. unsupported_claims_shown must be 0.
bugs       open P0/P1 items counted from docs/data/finance_bugs.json.
"""

import argparse
import hashlib
import importlib.util
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from compass import grounding  # noqa: E402
from compass.claims import verify  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
CASES = FIXTURES / "conversation_cases.json"
OUTPUTS = FIXTURES / "conversation_outputs.json"
BUGS = ROOT / "docs" / "data" / "finance_bugs.json"
FULL_COVERAGE = {"status": "full", "label": "October 2026", "note": None}
SEVERITIES, STATUSES = {"P0", "P1", "P2", "P3"}, {"open", "fixed"}


def load_benchmark():
    """Ticket 18's runner: its Git state and line-ending-safe file reading are reused here."""
    spec = importlib.util.spec_from_file_location("benchmark_runner", ROOT / "scripts/benchmark/run_benchmark.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_grounding(cases, recorded, ground=grounding.ground):
    shown, blocked = [], 0
    for case in cases:
        outputs = [recorded[o] if isinstance(o, str) else o for o in case["outputs"]]
        result = ground(case["answer"], outputs, coverage=FULL_COVERAGE)
        blocked += result.blocked_count
        shown += [claim.text for text in (result.text, *result.facts)
                  for claim in verify(text, outputs).unsupported]
    return {"answers_checked": len(cases), "unsupported_claims_shown": len(shown),
            "unsupported_claims_blocked": blocked}


def check_bugs(bugs):
    ids = [bug["id"] for bug in bugs]
    if len(ids) != len(set(ids)):
        raise ValueError("finance_bugs.json has a repeated id")
    for bug in bugs:   # a typo such as "Open" must not hide a bug from the count
        if bug["severity"] not in SEVERITIES or bug["status"] not in STATUSES:
            raise ValueError(f"{bug['id']}: unknown severity or status")
    still_open = [bug for bug in bugs if bug["status"] == "open" and bug["severity"] in ("P0", "P1")]
    return {"listed": len(bugs), "open_p0_p1": len(still_open),
            "open": [{key: bug[key] for key in ("id", "severity", "owner", "title")} for bug in still_open]}


def run():
    benchmark = load_benchmark()
    digest = hashlib.sha256()
    for path in (CASES, OUTPUTS, BUGS):
        digest.update(path.name.encode() + b"\0" + benchmark.text_bytes(path) + b"\0")
    commit, dirty = benchmark.git_state(ROOT)
    return {
        "ticket": "CMP-1126-D2-05 Release checks",
        "meta": {"git_commit": commit, "uncommitted_changes": dirty, "data_sha256": digest.hexdigest(),
                 "python": platform.python_version(), "os": platform.system(), "machine": platform.machine(),
                 "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "grounding": check_grounding(read(CASES)["cases"], read(OUTPUTS)["outputs"]),
        "bugs": check_bugs(read(BUGS)["bugs"]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write the release checks for the metrics page.")
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    report = run()
    path = args.out / "docs" / "data" / "release_checks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({**report["grounding"], "open_p0_p1": report["bugs"]["open_p0_p1"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
