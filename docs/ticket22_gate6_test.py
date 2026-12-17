import json
from pathlib import Path
from compass import db
from compass.importer import import_statement
from compass.mapping import SUPPORTED_MAPPINGS

conn = db.connect(":memory:")
fixture = Path("fixtures/synthetic_debit_credit_2026_Jan-Jun.csv").read_bytes()

result = import_statement(
    conn,
    fixture,
    "synthetic_debit_credit_2026_Jan-Jun.csv",
    source_namespace="debit-credit-demo",
    mapping=SUPPORTED_MAPPINGS["debit_credit"],
)

rows = db.list_transactions(conn)

summary = {
    "supported_mappings": list(SUPPORTED_MAPPINGS.keys()),
    "imported_rows": result.imported_rows,
    "issues": [i.reason for i in result.issues],
    "sample_rows": [
        {
            "source_id": r.source_transaction_id,
            "amount_cents": r.amount_cents,
            "posted_date": r.posted_date,
        }
        for r in rows[:3]
    ],
}

print("--- TICKET 22: ADDITIONAL CSV FORMAT ---")
print(json.dumps(summary, indent=2))

assert "canonical" in summary["supported_mappings"]
assert "debit_credit" in summary["supported_mappings"]
assert result.imported_rows == 3
assert result.issues == ()
print("\n--- ACCEPTANCE PASSED: Third supported CSV format imports correctly ---")