import json
from compass import db
from compass.importer import import_statement, read_headers, REQUIRED_COLUMNS

conn = db.connect(":memory:")

# 1. Supported canonical CSV
good = (
    b"date,description,amount,account,transaction_id\n"
    b"2026-01-01,Coffee,-5.00,Checking,TX1\n"
)
headers = read_headers(good)
assert tuple(headers) == REQUIRED_COLUMNS

r_good = import_statement(conn, good, "good.csv", source_namespace="test")

# 2. Unsupported CSV (wrong columns)
bad = (
    b"when,where,value\n"
    b"2026-01-01,Shop,-5.00\n"
)
r_bad = import_statement(conn, bad, "bad.csv", source_namespace="test")

# 3. Unsupported non-UTF8
r_non_utf8 = import_statement(conn, b"\xff\xfe\xfa", "binary.pdf", source_namespace="test")

results = {
    "required_columns": list(REQUIRED_COLUMNS),
    "canonical_csv_headers": headers,
    "good_imported_rows": r_good.imported_rows,
    "bad_imported_rows": r_bad.imported_rows,
    "bad_issues": [i.reason for i in r_bad.issues],
    "non_utf8_imported_rows": r_non_utf8.imported_rows,
    "non_utf8_issues": [i.reason for i in r_non_utf8.issues],
}

print("--- TICKET 19: CROSS-DEVICE SETUP AND DATA UI ---")
print(json.dumps(results, indent=2))

assert r_good.imported_rows == 1
assert r_bad.imported_rows == 0
assert r_non_utf8.imported_rows == 0

print("\n--- ACCEPTANCE PASSED: Supported format imports; unsupported format fails clearly ---")