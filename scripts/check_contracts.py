"""Ticket CMP-1114-D2-03: one command that fails if any UI contract drifted.

    python scripts/check_contracts.py          # check only (CI / before a PR); exit 1 on drift
    python scripts/check_contracts.py --fix    # regenerate schemas + fixtures, then show git diff --stat

The same checks also run inside `python -m pytest -q` (tests/python/test_contracts.py), so the
existing CI step already blocks a merge on drift. This script is the quick local version and
the optional extra CI step proposed to Dev 1 (docs/contracts.md).

PLACEHOLDER (Dev 1): not yet added to .github/workflows/python.yml - Dev 1 owns the CI file.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compass import export_schema, record_contracts  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fix", action="store_true", help="regenerate instead of only checking")
    args = parser.parse_args(argv)

    if args.fix:
        export_schema.main([])
        record_contracts.main([])
        subprocess.run(["git", "diff", "--stat", "--", "contracts", "tests/contracts"], cwd=ROOT, check=False)
        print("Review every changed number above, then commit model + contracts/ + tests/contracts/ together.")
        return 0

    status = export_schema.main(["--check"]) | record_contracts.main(["--check"])
    if status:
        print("\nContract drift. Run: python scripts/check_contracts.py --fix  (see docs/contracts.md)")
    return status


if __name__ == "__main__":
    sys.exit(main())
