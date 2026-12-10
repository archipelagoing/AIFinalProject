"""Offline tests for the reproducible local quantization benchmark harness."""

import json

import pytest

from scripts import benchmark_local_quantization as benchmark


def test_percentile_is_nearest_rank_and_reproducible():
    values = [30.0, 10.0, 20.0, 40.0]
    assert benchmark.percentile(values, 0.50) == 20.0
    assert benchmark.percentile(values, 0.95) == 40.0
    with pytest.raises(ValueError):
        benchmark.percentile([], 0.5)


def test_payloads_contain_no_statement_rows_or_amounts():
    route = json.dumps(benchmark._route_payload("fixture:Q4_K_M"))
    narration = json.dumps(benchmark._narration_payload("fixture:Q4_K_M"))
    assert "transaction" not in route.casefold()
    assert "amount_cents" not in route
    assert "transaction" not in narration.casefold()
    assert "amount" not in narration.casefold()


def test_run_requires_local_gguf_metadata(monkeypatch):
    monkeypatch.setattr(benchmark.ollama, "_post", lambda *args: {"details": {"format": "safetensors"}})
    with pytest.raises(ValueError, match="GGUF"):
        benchmark.run("fixture:Q4_K_M", warmups=0, samples=1)


def test_run_records_latency_and_rss_without_real_network(monkeypatch):
    calls = []

    def fake_post(path, payload, deadline):
        calls.append((path, payload))
        if path == "/api/show":
            return {"details": {"format": "gguf", "quantization_level": "Q4_K_M"}}
        if payload["format"] == benchmark.ollama.INTENT_SCHEMA:
            content = json.dumps({"tool": "get_income", "month": "2026-05", "category": None, "limit": 5})
        else:
            content = json.dumps({"message": benchmark.ollama.NARRATION_CHOICES[0]})
        return {"done": True, "message": {"content": content}}

    monkeypatch.setattr(benchmark.ollama, "_post", fake_post)
    monkeypatch.setattr(benchmark, "ollama_rss_mb", lambda: 123.5)
    report = benchmark.run("fixture:Q4_K_M", warmups=1, samples=3)
    assert report["status"] == "complete"
    assert report["workloads"]["validated_route"]["latency_ms"]["p50"] >= 0
    assert report["workloads"]["approved_narration"]["peak_ollama_rss_mb"] == 123.5
    assert len(calls) == 1 + 2 * (1 + 3)
    assert report["data_policy"]["transaction_rows_sent_to_model"] is False
