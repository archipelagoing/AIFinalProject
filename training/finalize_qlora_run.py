"""Finalize evidence for a completed local LoRA run without retraining."""
from __future__ import annotations
import json, platform
from pathlib import Path
import torch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "training/artifacts/g3d3_qwen3_1_7b_qlora"

def main() -> int:
    checkpoints = sorted(OUT.glob("checkpoint-*/trainer_state.json"), key=lambda p: int(p.parent.name.split("-")[-1]))
    if not checkpoints:
        raise SystemExit("No completed checkpoint trainer_state.json found")
    state_path = checkpoints[-1]
    state = json.loads(state_path.read_text())
    losses = [row for row in state.get("log_history", []) if "loss" in row or "eval_loss" in row]
    (OUT / "loss_curve.json").write_text(json.dumps(losses, indent=2) + "\n")
    metadata = {
        "run_id": "g3d3-01-qwen3-1.7b-qlora-v1", "status": "completed",
        "base_model": "Qwen/Qwen3-1.7B", "revision": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",
        "tokenizer_revision": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",
        "device": "mps", "machine": platform.machine(), "torch": torch.__version__,
        "mps_available": bool(torch.backends.mps.is_available()), "train_examples": 400,
        "validation_examples": 50, "optimizer_steps": state.get("global_step"),
        "final_eval_loss": next((x["eval_loss"] for x in reversed(losses) if "eval_loss" in x), None),
        "final_checkpoint": str(state_path.relative_to(ROOT)),
        "source_policy": "synthetic-template-only",
    }
    (OUT / "training_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
