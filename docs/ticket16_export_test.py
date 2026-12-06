import json
from compass import db, seed_synthetic
from compass.seed_synthetic import load_fixture

# 1. Setup database
conn = db.connect(":memory:")
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

# 2. Test Export
print("--- TICKET 3: PRIVACY SETTINGS ---")
export_json = db.export_all_data(conn)
parsed = json.loads(export_json)
print(f"Exported {len(parsed['transactions'])} transactions and {len(parsed['imports'])} imports.")

# 3. Test Deletion
db.clear_all_data(conn)
remaining = db.list_transactions(conn)
print(f"Records remaining after deletion: {len(remaining)}")

assert len(remaining) == 0, "Deletion failed!"
assert len(parsed['transactions']) > 0, "Export was empty!"

print("\n--- ACCEPTANCE PASSED: Export and Deletion demonstrable ---")