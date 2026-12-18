import json
from pathlib import Path

import pytest

from compass import slm_runtime


def manifest(tmp_path: Path, **overrides):
    data = json.loads(slm_runtime.MANIFEST_PATH.read_text())
    data.update(overrides)
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(data))
    return path


def test_status_reports_pinned_runtime_and_device():
    result = slm_runtime.status()
    assert result.base_model == "Qwen/Qwen3-1.7B"
    assert result.adapter_revision == "g3d3-01-qwen3-1.7b-qlora-v1"
    assert result.device in {"mps", "cpu", "unavailable"}


def test_missing_manifest_is_user_readable(tmp_path):
    with pytest.raises(slm_runtime.SLMRuntimeError, match="manifest is missing"):
        slm_runtime.status(manifest_path=tmp_path / "missing.json")


def test_invalid_manifest_is_rejected(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"manifest_version": "1.0"}))
    with pytest.raises(slm_runtime.SLMRuntimeError, match="missing required fields"):
        slm_runtime.status(manifest_path=path)


def test_missing_adapter_fails_load(tmp_path):
    path = manifest(tmp_path, adapter_path="does-not-exist")
    with pytest.raises(slm_runtime.SLMRuntimeError, match="adapter is missing"):
        slm_runtime.load(manifest_path=path)


def test_unsupported_device_is_reported(monkeypatch, tmp_path):
    monkeypatch.setattr(slm_runtime, "_device", lambda: ("unavailable", False))
    result = slm_runtime.status(manifest_path=manifest(tmp_path))
    assert result.available is False
    assert "device" in result.message.lower()


def test_generate_requires_prompt():
    with pytest.raises(slm_runtime.SLMRuntimeError, match="prompt"):
        slm_runtime.generate("", model=object(), tokenizer=object())
