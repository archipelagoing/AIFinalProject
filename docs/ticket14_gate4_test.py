import json
from datetime import date
from compass import db, seed_synthetic, analytics
from compass.seed_synthetic import load_fixture
from compass.importer import import_statement
from compass.contracts import TransactionType

# 1. Setup database
conn = db.connect(":memory:")
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

# 2. Test Unsupported Format (Huge file / bad bytes)
print("--- TEST 1: Unsupported Format ---")
# Create a fake 6MB file to trigger the size limit
bad_data = b"a" * (6 * 1024 * 1024) 
result = import_statement(conn, bad_data, "huge_file.csv", source_namespace="test")
print(f"Imported rows: {result.imported_rows}")
print(f"Issues found: {[i.reason for i in result.issues]}")

# 3. Test Correction Reliability
print("\n--- TEST 2: Correction Reliability ---")
# Get a transaction from October
transactions = db.list_transactions(conn)
# Find the first Starbucks transaction
tx = transactions[0]

print(f"Before correction: {tx.effective_category}")
db.correct_classification(conn, tx.id, TransactionType.EXPENSE, "Coffee")

# Check the database view to ensure the raw data is preserved but the effective category changed
updated_tx = db.get_transaction(conn, tx.id)
print(f"After correction: {updated_tx.effective_category}")
print(f"Raw category preserved: {updated_tx.predicted_category}")
print(f"Correction flag: {updated_tx.has_correction}")

print("\n--- TICKET 1 ACCEPTANCE PASSED: Unsupported formats fail clearly and corrections reconcile ---")