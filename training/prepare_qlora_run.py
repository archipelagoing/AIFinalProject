"""Validate and prepare a reproducible Gate 3 QLoRA run."""
from __future__ import annotations
import argparse, hashlib, json, platform, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="training/qlora_config.json")
    parser.add_argument("--output", default="training/artifacts/g3d3_qlora_run_manifest.json")
    args = parser.parse_args()
    config_path = ROOT / args.config
    config = json.loads(config_path.read_text())
    dataset_path, split_path = ROOT / config["dataset"], ROOT / config["split_manifest"]
    dataset = [json.loads(line) for line in dataset_path.read_text().splitlines() if line.strip()]
    split = json.loads(split_path.read_text())
    ids = {row["id"] for row in dataset}
    split_ids = {name: set(values) for name, values in split["splits"].items()}
    if set().union(*split_ids.values()) != ids:
        raise SystemExit("split manifest does not cover exactly the dataset IDs")
    if any(split_ids[a] & split_ids[b] for a in split_ids for b in split_ids if a < b):
        raise SystemExit("split leakage detected")
    if any(row.get("source") != "synthetic-template" for row in dataset):
        raise SystemExit("non-synthetic training source detected")
    manifest = {
        "status": "prepared-not-trained", "run_id": config["run_id"], "config": args.config,
        "config_sha256": sha256(config_path), "dataset": config["dataset"],
        "dataset_sha256": sha256(dataset_path), "split_manifest": config["split_manifest"],
        "split_manifest_sha256": sha256(split_path),
        "counts": {name: len(values) for name, values in split_ids.items()},
        "split_leakage_check": "passed", "source_policy_check": "passed",
        "base_model_revision_status": "pending-pinned-revision" if config["base_model_revision"] == "PIN_REQUIRED_BEFORE_TRAINING" else "pinned",
        "environment": {"python": sys.version, "platform": platform.platform(), "machine": platform.machine()},
        "training_command": "python -m training.run_qlora --config training/qlora_config.json",
        "blockers": ["Pin the exact base-model and tokenizer revision before training.", "Run in a GPU environment with torch, transformers, peft, trl, and bitsandbytes installed."]
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
