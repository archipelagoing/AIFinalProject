"""Merge the pinned local Compass PEFT adapter into its base model."""

from pathlib import Path

from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer


BASE = Path(
    "/Users/archi/.cache/huggingface/hub/models--Qwen--Qwen3-1.7B/"
    "snapshots/70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
)
ADAPTER = Path("training/artifacts/g3d3_qwen3_1_7b_qlora")
OUTPUT = Path("model/ollama/qwen3-1.7b-compass-merged")


def main() -> None:
    if not BASE.is_dir():
        raise SystemExit(f"Pinned base model is missing: {BASE}")
    if not (ADAPTER / "adapter_config.json").is_file():
        raise SystemExit(f"PEFT adapter is missing adapter_config.json: {ADAPTER}")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(BASE, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        BASE,
        torch_dtype="auto",
        device_map="cpu",
        local_files_only=True,
    )
    merged = PeftModel.from_pretrained(model, ADAPTER, local_files_only=True)
    merged = merged.merge_and_unload()
    merged.save_pretrained(OUTPUT, safe_serialization=True)
    tokenizer.save_pretrained(OUTPUT)
    print(f"Merged model written to {OUTPUT}")


if __name__ == "__main__":
    main()
