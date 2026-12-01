"""One-fixture integration contract for the Gate 2 import/correct/chat/X-Ray demo."""

from pathlib import Path

from compass import db, importer, questions
from compass.contracts import format_money


ROOT = Path(__file__).resolve().parents[2]


def test_gate2_import_correct_chat_and_xray_reconcile_on_one_fixture():
    connection = db.connect(":memory:")
    try:
        fixture_name = importer.DEMO_STATEMENTS[0]
        result = importer.import_statement(
            connection,
            (ROOT / "fixtures" / fixture_name).read_bytes(),
            fixture_name,
            source_namespace="gate2-integrated-demo",
        )
        assert result.ok and result.imported_rows == 158

        rows_before = db.list_transactions(connection)
        source = next(row for row in rows_before
                      if row.posted_date.startswith("2026-05") and row.description == "ALDI GROCERY")
        original_fields = {field: getattr(source, field) for field in db.SOURCE_FIELDS}
        corrected = db.correct_classification(connection, source.id, "expense", "Food at home")
        assert corrected.effective_category == "Food at home" and corrected.has_correction
        assert {field: getattr(corrected, field) for field in db.SOURCE_FIELDS} == original_fields

        rows_after = db.list_transactions(connection)
        request = questions.parse_question(
            "How much did I spend on Food at home in May 2026?", rows_after, "2026-05")
        answer = questions.execute(rows_after, request)

        # X-Ray rows are the inspectable receipt drawer shown under an answer.
        assert answer.amount_cents == 9452
        assert format_money(answer.amount_cents) == "$94.52"
        assert answer.formula == "Category expense outflows − category refunds: $94.52 − $0.00"
        assert len(answer.included_rows) == 1
        evidence = answer.included_rows[0]
        assert evidence.id == source.id
        assert evidence.source_transaction_id == source.source_transaction_id
        assert evidence.effective_category == "Food at home"
        assert evidence.amount_cents == -answer.amount_cents
        assert any(row.effective_type.value == "transfer" for row in answer.excluded_rows)
        assert all(row.id != evidence.id for row in answer.excluded_rows)
    finally:
        connection.close()
