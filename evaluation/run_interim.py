"""CLI for the CMP-1121-D4-01 interim paired evaluation."""

import argparse
import json
from pathlib import Path

from evaluation.paired import paired_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parent
    parser.add_argument("--cases", type=Path, default=root / "heldout_cases.json")
    parser.add_argument("--base", type=Path, default=root / "fixtures/base_outputs.json")
    parser.add_argument("--tuned", type=Path, default=root / "fixtures/tuned_outputs.json")
    parser.add_argument("--out", type=Path, default=Path("docs/demo/cmp-1121-d4-01-interim-evaluation.json"))
    args = parser.parse_args()
    report = paired_report(args.cases, args.base, args.tuned)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["metrics"], indent=2))
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()

