import json
from datetime import date
from compass import db, seed_synthetic, evidence
from compass.seed_synthetic import load_fixture
from compass.tool_contracts import DateRange

conn = db.connect(":memory:")
seed_synthetic.seed(conn, load_fixture())

# 1. Incomplete / partial period: November is partial (data stops Nov 4)
nov = DateRange(start=date(2026, 11, 1), end=date(2026, 12, 1))
nov_cov = evidence.coverage_for(conn, nov)

# 2. Full period: October is complete
oct_ = DateRange(start=date(2026, 10, 1), end=date(2026, 11, 1))
oct_cov = evidence.coverage_for(conn, oct_)

# 3. Bad merchant fallback: no alias matches -> bank description kept
raw_desc = conn.execute(
    "SELECT description FROM transactions WHERE id = 'T3'"
).fetchone()[0]
merchant_view = conn.execute(
    "SELECT merchant FROM transaction_merchants WHERE transaction_id = 'T3'"
).fetchone()[0]

results = {
    "november_complete": nov_cov.complete,
    "november_covered": [str(nov_cov.covered_start), str(nov_cov.covered_end)],
    "october_complete": oct_cov.complete,
    "october_covered": [str(oct_cov.covered_start), str(oct_cov.covered_end)],
    "merchant_raw_description": raw_desc,
    "merchant_normalized": merchant_view,
}

print("--- TICKET 20: WRAPPED COVERAGE / ERROR HANDLING ---")
print(json.dumps(results, indent=2))

assert results["october_complete"] is True
assert results["november_complete"] is False
assert results["merchant_normalized"]  # never blank

print("\n--- ACCEPTANCE PASSED: Incomplete period flagged; merchant fallback safe ---")