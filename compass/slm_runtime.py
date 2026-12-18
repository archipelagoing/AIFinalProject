"""Pinned local SLM runtime contract for the conversational core."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import platform
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "model" / "slm_runtime_manifest.json"


class SLMRuntimeError(RuntimeError):
    """A user-actionable local SLM configuration or runtime failure."""


@dataclass(frozen=True)
class RuntimeStatus:
    manifest_version: str
    base_model: str
    base_model_revision: str
    adapter_path: str
    adapter_revision: str
    tokenizer_revision: str
    quantization: str
    device: str
    available: bool
    loaded: bool
    message: str

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def _read_manifest(path: Path = MANIFEST_PATH) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SLMRuntimeError(f"Local SLM manifest is missing: {path}") from error
    except (OSError, json.JSONDecodeError) as error:
        raise SLMRuntimeError(f"Local SLM manifest is invalid: {path}") from error
    required = ("manifest_version", "base_model", "base_model_revision", "adapter_path",
                "adapter_revision", "tokenizer_revision", "quantization",
                "supported_devices")
    if not isinstance(data, dict) or any(not data.get(key) for key in required):
        raise SLMRuntimeError("Local SLM manifest is missing required fields.")
    if not isinstance(data["supported_devices"], list) or not data["supported_devices"]:
        raise SLMRuntimeError("Local SLM manifest has no supported devices.")
    return data


def _device() -> tuple[str, bool]:
    try:
        import torch
    except ImportError:
        return "unavailable", False
    if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        return "mps", True
    return "cpu", True


def status(*, manifest_path: Path = MANIFEST_PATH) -> RuntimeStatus:
    data = _read_manifest(manifest_path)
    device, available = _device()
    adapter = ROOT / data["adapter_path"]
    adapter_available = adapter.is_dir()
    supported = device in data["supported_devices"]
    ready = available and supported and adapter_available
    message = "Local SLM runtime ready." if ready else (
        "Local SLM adapter is missing." if not adapter_available else
        "No supported local SLM device is available."
    )
    return RuntimeStatus(data["manifest_version"], data["base_model"],
                         data["base_model_revision"], data["adapter_path"],
                         data["adapter_revision"], data["tokenizer_revision"],
                         data["quantization"], device, ready, False, message)


def load(*, manifest_path: Path = MANIFEST_PATH):
    """Load the pinned base model and adapter, or raise a typed error."""
    data = _read_manifest(manifest_path)
    adapter = ROOT / data["adapter_path"]
    if not adapter.is_dir():
        raise SLMRuntimeError(f"Local SLM adapter is missing: {adapter}")
    device, available = _device()
    if not available or device not in data["supported_devices"]:
        raise SLMRuntimeError("No supported local SLM device is available.")
    try:
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(data["base_model"], revision=data["tokenizer_revision"], local_files_only=True)
        base = AutoModelForCausalLM.from_pretrained(data["base_model"], revision=data["base_model_revision"], local_files_only=True)
        model = PeftModel.from_pretrained(base, str(adapter)).to(device)
        model.eval()
        return model, tokenizer
    except ImportError as error:
        raise SLMRuntimeError("Install the local SLM runtime dependencies: transformers and peft.") from error
    except Exception as error:
        raise SLMRuntimeError(f"Local SLM could not be loaded: {error}") from error


def generate(prompt: str, *, model, tokenizer, max_new_tokens: int = 256) -> str:
    """Generate local text from an already loaded model and tokenizer."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise SLMRuntimeError("Local SLM prompt must be non-empty text.")
    if type(max_new_tokens) is not int or not 1 <= max_new_tokens <= 2048:
        raise SLMRuntimeError("Local SLM generation limit is invalid.")
    device, available = _device()
    if not available:
        raise SLMRuntimeError("No supported local SLM device is available.")
    try:
        inputs = tokenizer(prompt, return_tensors="pt").to(device)
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        return tokenizer.decode(output[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)
    except TimeoutError as error:
        raise SLMRuntimeError("Local SLM generation timed out.") from error
    except Exception as error:
        raise SLMRuntimeError(f"Local SLM generation failed: {type(error).__name__}.") from error
