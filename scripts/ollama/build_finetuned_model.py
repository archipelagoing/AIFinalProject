"""Fail-closed builder for the optional fine-tuned Ollama artifact."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "model/slm_runtime_manifest.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_manifest(manifest: dict, llama_cpp: Path) -> tuple[Path, Path]:
    base_revision = manifest["base_model_revision"]
    base = Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen3-1.7B/snapshots" / base_revision
    adapter = ROOT / manifest["adapter_path"]
    tokenizer = base / "tokenizer.json"
    converter = llama_cpp / "convert_hf_to_gguf.py"
    quantizer = llama_cpp / "build/bin/llama-quantize"
    if not base.is_dir() or base.name != base_revision:
        raise SystemExit(f"Base revision mismatch or missing: {base}")
    if not (adapter / "adapter_config.json").is_file():
        raise SystemExit(f"Adapter revision missing or invalid: {adapter}")
    if not tokenizer.is_file():
        raise SystemExit(f"Pinned tokenizer missing: {tokenizer}")
    if not converter.is_file() or not quantizer.is_file():
        raise SystemExit("llama.cpp converter/quantizer is missing or not built")
    expected = manifest.get("ollama", {}).get("conversion_tool_revision")
    actual = subprocess.run(["git", "-C", str(llama_cpp), "rev-parse", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()
    if expected and actual != expected:
        raise SystemExit(f"llama.cpp revision mismatch: expected {expected}, got {actual}")
    return base, adapter


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--llama-cpp", type=Path, default=Path.home() / "llama.cpp")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST_PATH.read_text())
    check_manifest(manifest, args.llama_cpp)
    raise SystemExit("Inputs validated. Run merge_peft_adapter.py, then convert and quantize; no files were changed.")


if __name__ == "__main__":
    main()
