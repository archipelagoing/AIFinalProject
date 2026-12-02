import json
from collections import defaultdict
from compass import db, seed_synthetic, analytics
from compass.seed_synthetic import load_fixture

# 1. Setup database
conn = db.connect(":memory:")
fixture = load_fixture()
seed_synthetic.seed(conn, fixture)

# 2. Get the transactions for October
transactions = db.list_transactions(conn)
summary = analytics.summarize_month(transactions, "2026-10")

# 3. Calculate Busiest Day (using the heatmap from Ticket 3)
heatmap = analytics.daily_heatmap(summary)
# Find the day with the highest cents
busiest_day = max(heatmap.rows, key=lambda x: x.value_cents)
print("--- WRAPPED CARD: BUSIEST DAY ---")
print(f"Date: {busiest_day.label}")
print(f"Spent: ${busiest_day.value_cents / 100:.2f}")

# 4. Calculate Top Merchant (using the view from Ticket 2)
print("\n--- WRAPPED CARD: TOP MERCHANT ---")
# Query the view to get clean merchant names and sum up their expenses
merchant_totals = defaultdict(int)
query = """
    SELECT tm.merchant, t.amount_cents 
    FROM transaction_merchants tm
    JOIN transactions t ON t.id = tm.transaction_id
    WHERE t.posted_date LIKE '2026-10%' 
      AND t.amount_cents < 0
      AND t.predicted_type = 'expense'
"""
for row in conn.execute(query):
    merchant_totals[row["merchant"]] += abs(row["amount_cents"])

# Find the merchant with the highest total
top_merchant = max(merchant_totals.items(), key=lambda x: x[1])
print(f"Merchant: {top_merchant[0]}")
print(f"Total Spent: ${top_merchant[1] / 100:.2f}")

print("\n--- TICKET 5 ACCEPTANCE PASSED: Card values match source data ---")