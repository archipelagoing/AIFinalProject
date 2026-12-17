import json
from pathlib import Path

from compass import ollama


ROOT = Path(__file__).resolve().parents[2]


def test_manifest_has_built_ollama_identity():
    manifest = json.loads((ROOT / "model/slm_runtime_manifest.json").read_text())
    assert manifest["ollama"]["model_tag"] == "compass-qwen3-17b-v1:latest"
    assert len(manifest["ollama"]["digest"]) == 64


def test_ollama_rejects_non_loopback_host(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "example.com:11434")
    try:
        ollama._post("/api/version", {}, 9999999999)
    except ValueError as error:
        assert "loopback" in str(error)
    else:
        raise AssertionError("remote Ollama host was not rejected")


def test_ollama_payload_contract_does_not_include_transaction_rows():
    source = (ROOT / "compass/ollama.py").read_text()
    assert "transaction_rows" not in source
    assert "calculated amounts never enter the prompt" in source.lower()
