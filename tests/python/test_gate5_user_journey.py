"""CMP-1126-D4-01: complete local-first Gate 5 user journey."""

from pathlib import Path
import socket

from streamlit.testing.v1 import AppTest

from compass import db


ROOT = Path(__file__).resolve().parents[2]


def _metric(app, label):
    return next(item.value for item in app.metric if item.label == label)


def _run(app):
    app.run(timeout=30)
    assert not app.exception and not app.error
    return app


def test_gate5_complete_user_journey_is_local_and_deletable(monkeypatch, tmp_path):
    """Exercise import -> correction -> chat/X-Ray -> Wrapped -> What If -> settings -> delete."""

    database = tmp_path / "gate5-journey.db"
    monkeypatch.setenv("COMPASS_DB_PATH", str(database))

    # The release journey must not open a network connection, even when the
    # optional local-model controls are present in the UI.
    network_attempts = []

    def forbidden_connect(*args, **kwargs):
        network_attempts.append((args, kwargs))
        raise AssertionError("Gate 5 journey attempted a network connection")

    monkeypatch.setattr(socket.socket, "connect", forbidden_connect)

    app = _run(AppTest.from_file(str(ROOT / "app.py")))

    # Import: use only the bundled fictional statements and assert the local
    # import report before exercising downstream views.
    assert app.button(key="clear_all_data").disabled
    app.button(key="load_checking").click()
    _run(app)
    app.button(key="load_savings").click()
    _run(app)
    assert any("Imported" in item.value for item in app.success)
    connection = db.connect(database)
    assert len(db.list_transactions(connection)) == 164
    connection.close()
    assert _metric(app, "Verified surplus") == "$747.06"

    # Correction: save an override, then verify it is persisted separately
    # from the original source row and survives an app restart.
    connection = db.connect(database)
    row = next(row for row in db.list_transactions(connection)
                if row.posted_date.startswith("2026-05") and row.effective_category == "Groceries")
    original_description = row.description
    connection.close()
    app.radio(key="workspace_route").set_value("Transactions")
    _run(app)
    app.selectbox(key="review_row_2026-05").select(row.id)
    _run(app)
    app.text_input(key=f"edit_category_{row.id}_0").input("Food at home")
    next(button for button in app.button if button.label == "Save classification").click()
    _run(app)
    connection = db.connect(database)
    corrected = db.get_transaction(connection, row.id)
    assert corrected.effective_category == "Food at home"
    assert corrected.description == original_description
    connection.close()

    # Chat + X-Ray: deterministic answer and visible source-row evidence.
    app.radio(key="workspace_route").set_value("Home")
    _run(app)
    app.text_input(key="ask_input").input("surplus in May 2026")
    next(button for button in app.button if button.label == "Ask Compass").click()
    _run(app)
    assert _metric(app, "Ask Compass result") == "$747.06"
    evidence_frames = [frame.value for frame in app.dataframe]
    assert any("Source ID" in frame.columns and "Local record ID" in frame.columns
               for frame in evidence_frames)

    # Wrapped: reveal the story calculation and its source-row drawer.
    app.radio(key="workspace_route").set_value("Wrapped")
    _run(app)
    app.radio(key="wrapped_card_2026-05").set_value("Reveal")
    _run(app)
    assert _metric(app, "Classified surplus") == "$747.06"
    assert any("Source ID" in frame.value.columns for frame in app.dataframe)

    # What If: the Home snapshot includes the deterministic scenario controls.
    app.radio(key="workspace_route").set_value("Home")
    _run(app)
    app.selectbox(key="scenario_mode").select("replace")
    _run(app)
    assert _metric(app, "Projected monthly surplus") == "$522.06"

    # Settings/privacy: deletion is gated by both explicit acknowledgement and
    # the exact confirmation phrase, then verified from a new DB connection.
    assert app.button(key="clear_all_data").disabled
    app.checkbox(key="delete_confirm").check()
    _run(app)
    assert app.button(key="clear_all_data").disabled
    app.text_input(key="delete_phrase").input("DELETE")
    _run(app)
    assert not app.button(key="clear_all_data").disabled
    app.button(key="clear_all_data").click()
    _run(app)
    assert any("All imported local records were cleared" in item.value for item in app.success)
    assert any("No transactions imported yet" in item.value for item in app.info)

    connection = db.connect(database)
    assert db.list_transactions(connection) == []
    assert db.list_imports(connection) == []
    connection.close()

    reopened = _run(AppTest.from_file(str(ROOT / "app.py")))
    assert any("No transactions imported yet" in item.value for item in reopened.info)
    assert network_attempts == []
