import sqlite3
import json
from datetime import date
from compass import db, seed_synthetic
from compass.seed_synthetic import load_fixture
from compass.tools import category_summary, explain_total
from compass.xray import build_xray

# 1. Setup database
conn = db.connect(":memory:")

# 2. Seed the data
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

# 3. Define the period
start_date = date(2026, 10, 1)
end_date = date(2026, 11, 1)

# 4. Ask a question
result = category_summary(conn, start_date, end_date)

# 5. Build the X-Ray target with the final missing key
target = {
    "measure": "spending",
    "result_id": result.result_id,
    "label": "Total Spending for October",
    "key": "total_spending",
    "headline_cents": result.total_spending_cents,  # <-- THE MISSING KEY
    "period": {
        "start": start_date.isoformat(),
        "end": end_date.isoformat()
    }
}

# 6. Build the X-Ray
xray_data = build_xray(conn, target)

print("--- TICKET 1 ARTIFACT: Wrapped Data Provenance API ---")
print(json.dumps(xray_data, indent=2))

# 7. Prove the evidence resolves
resolved = explain_total(conn, result.result_id)
print(f"\n--- EVIDENCE RESOLVED ---")
print(f"Included Sum (Bank Signed): {resolved.included_sum_cents} cents")
print(f"Evidence IDs: {resolved.evidence_ids}")
print(f"Excluded: {resolved.excluded}")