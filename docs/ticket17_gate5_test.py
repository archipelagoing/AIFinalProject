import json
from compass import db
from compass.importer import import_statement, MAX_FILE_BYTES

conn = db.connect(":memory:")
results = {}

# 1. Malformed CSV bytes (invalid UTF-8)
r1 = import_statement(conn, b"\xff\xfe\xfa\x00\x80", "bad.csv", source_namespace="test")
results["malformed_utf8"] = {
    "imported_rows": r1.imported_rows,
    "issues": [i.reason for i in r1.issues],
}

# 2. Broken CSV quoting
r2 = import_statement(
    conn,
    b'date,description,amount,account,transaction_id\n2026-01-01,"unterminated,-10.00,Checking,TX1\n',
    "quote.csv",
    source_namespace="test",
)
results["broken_quoting"] = {
    "imported_rows": r2.imported_rows,
    "issues": [i.reason for i in r2.issues],
}

# 3. Oversized file (> 5 MB)
r3 = import_statement(conn, b"a" * (MAX_FILE_BYTES + 1), "huge.csv", source_namespace="test")
results["oversized_file"] = {
    "imported_rows": r3.imported_rows,
    "issues": [i.reason for i in r3.issues],
}

# 4. Malicious / invalid filenames (unique transaction ID per case)
malicious_names = ["", "   ", "../../etc/passwd", "a\x00b.csv", "😈💀.csv"]
results["malicious_filenames"] = []
for idx, name in enumerate(malicious_names):
    csv = f"date,description,amount,account,transaction_id\n2026-01-01,Test,-10.00,Checking,TX_M{idx}\n".encode()
    r = import_statement(conn, csv, name, source_namespace="test")
    results["malicious_filenames"].append({
        "filename": repr(name),
        "imported_rows": r.imported_rows,
        "issues": [i.reason for i in r.issues],
    })

# 5. Duplicate detection
good_csv = b"date,description,amount,account,transaction_id\n2026-01-01,Coffee,-5.00,Checking,TX_DUP\n"
first = import_statement(conn, good_csv, "dup1.csv", source_namespace="test")
second = import_statement(conn, good_csv, "dup2.csv", source_namespace="test")
results["duplicate_detection"] = {
    "first_imported": first.imported_rows,
    "second_imported": second.imported_rows,
    "second_duplicate_flag": second.duplicate,
}

print("--- TICKET 17: IMPORT AND PRIVACY ROBUSTNESS ---")
print(json.dumps(results, indent=2))

assert results["malformed_utf8"]["imported_rows"] == 0
assert results["broken_quoting"]["imported_rows"] == 0
assert results["oversized_file"]["imported_rows"] == 0

for item in results["malicious_filenames"]:
    if item["filename"] in ("''", "'   '", "'../../etc/passwd'", "'a\\x00b.csv'"):
        assert item["imported_rows"] == 0, item
    else:
        # Unicode emoji filename is not a path/control-character attack and may be accepted.
        assert item["imported_rows"] == 1, item

assert results["duplicate_detection"]["first_imported"] == 1
assert results["duplicate_detection"]["second_imported"] == 0
assert results["duplicate_detection"]["second_duplicate_flag"] is True

print("\n--- ACCEPTANCE PASSED: All malformed / oversized / malicious / duplicate inputs safely rejected ---")