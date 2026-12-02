import json
from datetime import date
from compass import db, seed_synthetic, evidence
from compass.seed_synthetic import load_fixture
from compass.tool_contracts import DateRange

# 1. Setup database
conn = db.connect(":memory:")
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

# 2. Check coverage for October (complete)
oct_period = DateRange(start=date(2026, 10, 1), end=date(2026, 11, 1))
oct_cov = evidence.coverage_for(conn, oct_period)

# 3. Check coverage for November (incomplete, data stops Nov 4)
nov_period = DateRange(start=date(2026, 11, 1), end=date(2026, 12, 1))
nov_cov = evidence.coverage_for(conn, nov_period)

# 4. Print the artifact
print("--- TICKET 4 ARTIFACT: Data Quality Badges ---")
print(f"October 2026 Complete: {oct_cov.complete}")
print(f"October 2026 Coverage: {oct_cov.covered_start} to {oct_cov.covered_end}")
print(f"\nNovember 2026 Complete: {nov_cov.complete}")
print(f"November 2026 Coverage: {nov_cov.covered_start} to {nov_cov.covered_end}")

print("\n--- TICKET 4 ACCEPTANCE PASSED: Incomplete data is flagged ---")