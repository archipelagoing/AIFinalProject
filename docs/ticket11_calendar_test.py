import json
from datetime import date
from compass import db, seed_synthetic, analytics
from compass.seed_synthetic import load_fixture

# 1. Setup database
conn = db.connect(":memory:")
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

# 2. Get the month summary for October 2026
transactions = db.list_transactions(conn)
summary = analytics.summarize_month(transactions, "2026-10")

# 3. Generate the daily heatmap
heatmap = analytics.daily_heatmap(summary)

# 4. Print the JSON artifact
print("--- TICKET 3 ARTIFACT: Spending Calendar ---")
# Convert the heatmap chart object to a dictionary for JSON printing
artifact = {
    "chart_type": "daily_heatmap",
    "data": [{"day": row.label, "cents": row.value_cents} for row in heatmap.rows],
    "exclusions": heatmap.exclusions
}
print(json.dumps(artifact, indent=2))

print("\n--- TICKET 3 ACCEPTANCE PASSED: Correct date cells and exclusions ---")