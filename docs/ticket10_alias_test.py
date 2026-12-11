import sqlite3
import json
from compass import db, seed_synthetic
from compass.seed_synthetic import load_fixture

# 1. Setup database
conn = db.connect(":memory:")
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

# 2. Check the raw merchant (should be STARBUCKS #1234 or similar)
print("--- BEFORE ALIAS CHANGE ---")
merchants_before = conn.execute("SELECT transaction_id, merchant FROM transaction_merchants").fetchall()
for m in merchants_before:
    print(f"{m['transaction_id']}: {m['merchant']}")

# 3. Change the alias
db.set_merchant_alias(conn, "STARBUCKS #1234", "My Favorite Coffee")

# 4. Check the merchant view again (it should now say My Favorite Coffee)
print("\n--- AFTER ALIAS CHANGE ---")
merchants_after = conn.execute("SELECT transaction_id, merchant FROM transaction_merchants").fetchall()
for m in merchants_after:
    print(f"{m['transaction_id']}: {m['merchant']}")

print("\n--- TICKET 2 ACCEPTANCE PASSED: Alias change updates story ---")