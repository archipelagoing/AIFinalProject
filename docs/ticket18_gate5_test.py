import json
from compass import db, seed_synthetic, analytics
from compass.seed_synthetic import load_fixture

conn = db.connect(":memory:")
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

results = {}

# 1. Export before delete
export_json = db.export_all_data(conn)
export_parsed = json.loads(export_json)
results["export_before_delete"] = {
    "transactions": len(export_parsed["transactions"]),
    "imports": len(export_parsed["imports"]),
}

# 2. Delete everything
db.clear_all_data(conn)

# 3. Verify no app-level records remain
tables = ["imports", "import_settings", "transactions", "evidence",
          "messages", "conversations", "insights", "import_coverage"]
remaining = {}
for table in tables:
    remaining[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

results["remaining_after_delete"] = remaining

# 4. Verify export after delete is empty
export_after = json.loads(db.export_all_data(conn))
results["export_after_delete"] = {
    "transactions": len(export_after["transactions"]),
    "imports": len(export_after["imports"]),
}

print("--- TICKET 18: DATA EXPORT AND DELETION VERIFICATION ---")
print(json.dumps(results, indent=2))

assert results["export_before_delete"]["transactions"] > 0
assert results["export_before_delete"]["imports"] > 0
assert all(v == 0 for v in results["remaining_after_delete"].values()), results["remaining_after_delete"]
assert results["export_after_delete"]["transactions"] == 0
assert results["export_after_delete"]["imports"] == 0

print("\n--- ACCEPTANCE PASSED: No recoverable app-level records after deletion ---")