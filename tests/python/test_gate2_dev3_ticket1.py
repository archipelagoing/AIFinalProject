"""Gate 2 Dev 3 Ticket 1: deterministic end-to-end conversation traces."""

from dataclasses import asdict
import json
from pathlib import Path

import pytest

from compass import db, importer, ollama, questions


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def transactions():
    connection = db.connect(":memory:")
    for name in importer.DEMO_STATEMENTS:
        assert importer.import_statement(connection, (ROOT / "fixtures" / name).read_bytes(), name).ok
    rows = db.list_transactions(connection)
    yield rows
    connection.close()


def test_three_gate2_questions_route_execute_and_return_evidence(transactions):
    cases = [
        ("What was my income in May 2026?", "get_income", 370000),
        ("How much did I spend on Restaurants in April 2026?", "get_category_spending", None),
        ("What was my surplus in June 2026?", "get_surplus", 171145),
    ]
    traces = []
    for question, expected_tool, expected_amount in cases:
        request, status = ollama.route(question, transactions, "2026-05")
        answer = questions.execute(transactions, request)
        assert request.tool == expected_tool
        assert status == "Deterministic routing"
        assert answer.included_rows
        assert all(row.posted_date.startswith(request.month) for row in answer.included_rows)
        assert all(row.id for row in answer.included_rows)
        if expected_amount is not None:
            assert answer.amount_cents == expected_amount
        traces.append({
            "question": question,
            "request": asdict(request),
            "amount_cents": answer.amount_cents,
            "evidence_ids": [row.id for row in answer.included_rows],
            "formula": answer.formula,
        })
    assert traces[1]["request"]["category"] == "Restaurants"
    assert all(trace["evidence_ids"] for trace in traces)
    json.dumps(traces)  # The trace is JSON-serializable for attached evidence.


@pytest.mark.parametrize("question", [
    "Can I afford a mortgage?",
    "What were my expenses in May and June 2026?",
    "Show 99 largest expenses in May 2026",
])
def test_gate2_unsupported_requests_fail_before_tool_execution(transactions, question, monkeypatch):
    monkeypatch.setattr(questions, "execute", lambda *args: pytest.fail("unsupported request reached execution"))
    with pytest.raises(ValueError):
        ollama.route(question, transactions, "2026-05")
