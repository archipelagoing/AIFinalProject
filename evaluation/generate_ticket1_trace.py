"""Generate the Gate 2 Dev 3 Ticket 1 conversation evidence artifact."""

from dataclasses import asdict
import json
from pathlib import Path

from compass import db, importer, ollama, questions


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "evaluation" / "artifacts" / "g2d3_ticket1_conversation_traces.json"


def main() -> None:
    connection = db.connect(":memory:")
    try:
        for name in importer.DEMO_STATEMENTS:
            result = importer.import_statement(connection, (ROOT / "fixtures" / name).read_bytes(), name)
            if not result.ok:
                raise RuntimeError(f"fixture import failed: {name}: {result.issues}")
        rows = db.list_transactions(connection)
        questions_to_run = [
            "What was my income in May 2026?",
            "How much did I spend on Restaurants in April 2026?",
            "What was my surplus in June 2026?",
        ]
        traces = []
        for text in questions_to_run:
            request, routing_status = ollama.route(text, rows, "2026-05")
            answer = questions.execute(rows, request)
            traces.append({
                "question": text,
                "routing_status": routing_status,
                "request": asdict(request),
                "answer": {
                    "amount_cents": answer.amount_cents,
                    "formula": answer.formula,
                    "covered_start": answer.covered_start,
                    "covered_end": answer.covered_end,
                    "evidence_ids": [row.id for row in answer.included_rows],
                    "source_transaction_ids": [row.source_transaction_id for row in answer.included_rows],
                },
            })
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps({"fixture": "synthetic_demo", "traces": traces}, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {len(traces)} traces to {OUTPUT}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
