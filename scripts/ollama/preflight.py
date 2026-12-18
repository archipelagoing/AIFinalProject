"""Fail-closed preflight for the optional Ollama adapter path."""
from pathlib import Path
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
ADAPTER = ROOT / "training/artifacts/g3d3_qwen3_1_7b_qlora/adapter_model.safetensors"
CONVERTED = ROOT / "model/ollama/qwen3-1.7b-compass-q4_k_m.gguf"


def main() -> int:
    ollama = shutil.which("ollama")
    if not ollama:
        print("Ollama is not installed; optional path unavailable.")
        return 1
    version = subprocess.run([ollama, "--version"], capture_output=True, text=True, check=False).stdout.strip()
    print(version or "Ollama version unavailable")
    if not ADAPTER.is_file():
        print(f"PEFT adapter missing: {ADAPTER}")
        return 1
    if not CONVERTED.is_file():
        print(f"Merged Compass GGUF missing: {CONVERTED}")
        print("Run scripts/ollama/merge_peft_adapter.py and the llama.cpp conversion steps.")
        return 2
    print("Merged Compass GGUF found; run parity evaluation before tagging.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
