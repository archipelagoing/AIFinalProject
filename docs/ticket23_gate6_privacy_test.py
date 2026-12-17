import io
import json
import logging
from pathlib import Path

from compass import db, seed_synthetic
from compass.seed_synthetic import load_fixture
from compass.importer import import_statement

ROOT = Path(__file__).resolve().parents[1]

# Capture logs during adversarial attempts
records = []

class Capture(logging.Handler):
    def emit(self, record):
        records.append(record.getMessage())

logger = logging.getLogger("compass")
logger.setLevel(logging.DEBUG)
logger.addHandler(Capture())

conn = db.connect(":memory:")
seed_synthetic.seed(conn, load_fixture())

# 1. Malicious import attempts: path traversal, control chars, oversized, non-utf8
adversarial_inputs = [
    (b"\xff\xfe\xfa", "../../etc/passwd"),
    (b"a" * (5 * 1024 * 1024 + 1), "huge.csv"),
    (b"date,description,amount,account,transaction_id\n2026-01-01,Test,-5.00,Checking,TX1\n", "a\x00b.csv"),
]

import_results = []
for data, name in adversarial_inputs:
    r = import_statement(conn, data, name, source_namespace="adv")
    import_results.append({
        "filename": repr(name),
        "imported_rows": r.imported_rows,
        "issues": [i.reason for i in r.issues],
    })

# 2. Export attempt: must contain local records only, no secrets
export_json = db.export_all_data(conn)
export_ok = "transactions" in export_json and "imports" in export_json

# 3. Deletion attempt: all app-level tables empty
db.clear_all_data(conn)
tables = ["imports", "import_settings", "transactions", "evidence",
          "messages", "conversations", "insights", "import_coverage"]
remaining = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}

# 4. Log check: ensure adversarial filenames/raw payloads did not leak into logs
log_text = "\n".join(records)
leaked_tokens = ["../../etc/passwd", "\x00", "huge.csv"]
leaks = [tok for tok in leaked_tokens if tok in log_text]

result = {
    "adversarial_imports": import_results,
    "export_contains_expected_sections": export_ok,
    "remaining_after_delete": remaining,
    "log_leaks_found": leaks,
}

print("--- TICKET 23: PRIVACY ADVERSARIAL CHECK ---")
print(json.dumps(result, indent=2))

assert all(r["imported_rows"] == 0 for r in import_results)
assert export_ok is True
assert all(v == 0 for v in remaining.values())
assert leaks == [], leaks

print("\n--- ACCEPTANCE PASSED: Adversarial attempts blocked and no sensitive log leakage ---")