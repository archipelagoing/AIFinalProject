"""CLI for creating the Gate 2 Dev 3 synthetic SFT JSONL artifact."""

import argparse

import json
from pathlib import Path

from training.pipeline import generate_examples, quality_report, split_examples, write_jsonl


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", nargs="?", default="training/artifacts/g2d3_sft.jsonl")
    parser.add_argument("--count", type=int, default=500)
    args = parser.parse_args()
    examples = generate_examples(args.count)
    splits = split_examples(examples)
    report = quality_report(splits)
    if not report["passed"]:
        raise SystemExit(json.dumps(report, indent=2))
    count = write_jsonl(args.output, examples)
    destination = Path(args.output)
    manifest = destination.with_name(destination.stem + "_split_manifest.json")
    manifest.write_text(json.dumps({"seed": "g2d3", "splits": {key: [row["id"] for row in value] for key, value in splits.items()}, "quality": report}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {count} validated synthetic examples to {args.output}")
    print(f"wrote split manifest and quality report to {manifest}")


if __name__ == "__main__":
    main()
