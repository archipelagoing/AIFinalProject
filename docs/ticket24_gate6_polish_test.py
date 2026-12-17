import json
from datetime import date
from compass import db, seed_synthetic, analytics, evidence
from compass.seed_synthetic import load_fixture
from compass.tool_contracts import DateRange
from compass.tools import merchant_summary, explain_total

conn = db.connect(":memory:")
seed_synthetic.seed(conn, load_fixture())

transactions = db.list_transactions(conn)
summary = analytics.summarize_month(transactions, "2026-10")

# 1. Heatmap labels
heatmap = analytics.daily_heatmap(summary)
heatmap_rows = [
    {"label": row.label, "value_cents": row.value_cents}
    for row in heatmap.rows
]

# 2. Receipts navigation: evidence for a merchant total resolves
merchant_result = merchant_summary(
    conn,
    date(2026, 10, 1),
    date(2026, 11, 1),
    merchant="Starbucks",
)
receipts = explain_total(conn, merchant_result.result_id)

# 3. Source coverage regression: November must be partial
nov = DateRange(start=date(2026, 11, 1), end=date(2026, 12, 1))
nov_cov = evidence.coverage_for(conn, nov)
oct_ = DateRange(start=date(2026, 10, 1), end=date(2026, 11, 1))
oct_cov = evidence.coverage_for(conn, oct_)

result = {
    "heatmap_rows": heatmap_rows,
    "heatmap_exclusions": list(heatmap.exclusions),
    "receipts_result_id": merchant_result.result_id,
    "receipts_evidence_ids": list(receipts.evidence_ids),
    "receipts_excluded_count": len(receipts.excluded),
    "october_complete": oct_cov.complete,
    "november_complete": nov_cov.complete,
    "november_covered": [str(nov_cov.covered_start), str(nov_cov.covered_end)],
}

print("--- TICKET 24: WRAPPED INTEGRATION POLISH ---")
print(json.dumps(result, indent=2))

assert heatmap_rows, "heatmap should contain daily rows"
assert len(receipts.evidence_ids) >= 1, "receipts navigation must resolve evidence"
assert oct_cov.complete is True
assert nov_cov.complete is False

print("\n--- ACCEPTANCE PASSED: Heatmap labels, receipts navigation, and source coverage verified ---")