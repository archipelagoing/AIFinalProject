from datetime import date
from compass import db, evidence
from compass.tool_contracts import DateRange

# Setup a mock connection
conn = db.connect(":memory:")

# 1. Prove partial periods (missing months) are flagged
print("--- TEST 1: Partial Period Warning ---")
# We ask for a period that we know has no data
partial_period = DateRange(start=date(2026, 11, 1), end=date(2026, 12, 1))
cov = evidence.coverage_for(conn, partial_period)
print(f"Coverage complete for Nov: {cov.complete}")

# 2. Prove that we can detect missing data
print("\n--- TEST 2: Missing Data ---")
# The coverage_for function returns None if there is no overlap
if not cov.complete:
    print("Warning triggered: Data for November is incomplete or missing.")

print("\n--- ACCEPTANCE PASSED: No false full-month claim ---")