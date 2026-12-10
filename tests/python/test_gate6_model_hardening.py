"""CMP-1128-D4-01 release-frozen adapter, offline fallback, and recovery checks."""

import json
from pathlib import Path
from types import SimpleNamespace

from compass import db, ollama
from compass.questions import Request


ROOT = Path(__file__).resolve().parents[2]
ROWS = [SimpleNamespace(posted_date="2026-05-01")]


def test_release_adapter_revision_is_source_controlled_and_audited():
    from scripts.audit_privacy import model_release_contract

    assert ollama.FROZEN_ADAPTER_REVISION == "compass-adapter:v3"
    assert ollama.release_adapter_is_frozen("compass-adapter:v3")
    assert not ollama.release_adapter_is_frozen("compass-adapter:v4")
    assert model_release_contract(ROOT)


def test_unpinned_release_model_is_rejected_before_local_transport(monkeypatch):
    calls = []

    def forbidden(*args):
        calls.append(args)
        raise AssertionError("An unpinned release adapter must not contact Ollama")

    monkeypatch.setattr(ollama, "_post", forbidden)
    request, status = ollama.route(
        "income in May 2026", ROWS, "2026-05", model="compass-adapter:v4",
        enabled=ollama.release_adapter_is_frozen("compass-adapter:v4"),
        local_only_confirmed=True,
    )
    assert request == Request("get_income", "2026-05")
    assert "Deterministic routing" in status
    assert calls == []


def test_unpinned_ui_routing_model_is_empty_before_dispatch():
    source = (ROOT / "app.py").read_text()
    assert 'routing_model = model if ollama.release_adapter_is_frozen(model) else ""' in source


def test_adapter_failure_is_recoverable_and_never_changes_deterministic_answer(monkeypatch):
    def fail(*args):
        raise ConnectionRefusedError()

    monkeypatch.setattr(ollama, "_post", fail)
    request, status = ollama.route(
        "income in May 2026", ROWS, "2026-05", model=ollama.FROZEN_ADAPTER_REVISION,
        enabled=True, local_only_confirmed=True,
    )
    assert request == Request("get_income", "2026-05")
    assert "fallback" in status


def test_privacy_artifact_declares_offline_and_fixture_only_model_policy():
    artifact = json.loads((ROOT / "docs/demo/cmp-1128-d4-01-verification.json").read_text())
    assert artifact["ticket"] == "CMP-1128-D4-01"
    assert artifact["adapter_revision"] == ollama.FROZEN_ADAPTER_REVISION
    assert artifact["data_policy"] == {
        "transaction_rows_sent_to_model": False,
        "real_statements_sent_to_model": False,
        "external_network_required": False,
    }
