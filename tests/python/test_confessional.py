"""Consented local context remains separate from transaction facts."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from compass import db, importer

ROOT = Path(__file__).resolve().parents[2]


def test_context_requires_consent_is_separate_and_user_deletable():
    connection = db.connect(":memory:")
    try:
        with pytest.raises(ValueError, match="consent"):
            db.save_user_context(connection, "A personal explanation", consent=False)
        for content, period in [("  ", None), ("context", "May 2026"), ("x" * 2001, None)]:
            with pytest.raises(ValueError):
                db.save_user_context(connection, content, period, consent=True)

        record = db.save_user_context(connection, "A personal explanation", "2026-05", consent=True)
        assert db.list_user_context(connection) == [record]
        assert db.list_user_context(connection, "2026-04") == []
        assert db.list_transactions(connection) == []
        assert db.delete_user_context(connection, record["id"])
        assert not db.delete_user_context(connection, record["id"])
    finally:
        connection.close()


def test_clear_all_local_data_also_removes_consented_context():
    connection = db.connect(":memory:")
    db.save_user_context(connection, "Keep this separate from transaction facts.", consent=True)
    db.clear_all_data(connection)
    assert db.list_user_context(connection) == []
    connection.close()


def test_confessional_decline_does_not_save_and_followup_uses_transaction_rows(monkeypatch, tmp_path):
    database = tmp_path / "confessional.db"
    monkeypatch.setenv("COMPASS_DB_PATH", str(database))
    connection = db.connect(database)
    fixture = importer.DEMO_STATEMENTS[0]
    imported = importer.import_statement(connection, (ROOT / "fixtures" / fixture).read_bytes(),
                                         fixture, source_namespace="confessional-test")
    assert imported.ok
    transactions_before = db.list_transactions(connection)
    connection.close()

    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    app.radio(key="workspace_route").set_value("Confessional").run(timeout=30)
    app.text_area(key="confessional_draft").input("Do not remember this explanation.")
    app.checkbox(key="confessional_consent").check()
    app.button(key="confessional_decline").click().run(timeout=30)
    assert not app.exception
    assert any("You chose not to share" in item.value for item in app.info)
    connection = db.connect(database)
    assert db.list_user_context(connection) == []
    connection.close()

    app.text_input(key="confessional_followup").input("What was my surplus in May 2026?")
    app.button(key="confessional_followup_submit").click().run(timeout=30)
    assert not app.exception and not app.error
    assert any(metric.label == "Source-row result" and metric.value == "$747.06" for metric in app.metric)
    connection = db.connect(database)
    assert db.list_transactions(connection) == transactions_before
    assert db.list_user_context(connection) == []
    connection.close()


def test_confessional_memory_requires_opt_in_and_can_be_forgotten(monkeypatch, tmp_path):
    database = tmp_path / "memory.db"
    monkeypatch.setenv("COMPASS_DB_PATH", str(database))
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    app.radio(key="workspace_route").set_value("Confessional").run(timeout=30)
    app.text_area(key="confessional_draft").input("This purchase was for a family event.")
    # Sharing without ticking memory keeps the explanation in this session only.
    app.button(key="confessional_share").click().run(timeout=30)
    assert not app.exception
    assert any("session only" in item.value for item in app.info)
    connection = db.connect(database)
    assert db.list_user_context(connection) == []
    connection.close()

    app.checkbox(key="confessional_consent").check()
    app.button(key="confessional_share").click().run(timeout=30)
    assert not app.exception and not app.error
    connection = db.connect(database)
    saved = db.list_user_context(connection)
    assert len(saved) == 1 and saved[0]["content"] == "This purchase was for a family event."
    assert db.list_transactions(connection) == []
    connection.close()
    forget = next(button for button in app.button if button.key == f"forget_context_{saved[0]['id']}")
    forget.click().run(timeout=30)
    connection = db.connect(database)
    assert db.list_user_context(connection) == []
    connection.close()
