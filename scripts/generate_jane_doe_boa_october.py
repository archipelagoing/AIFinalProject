"""Generate 20 fictional October 2026 Bank of America-style statements for Jane Doe."""

from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path
import random


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "scripts" / "synthetic_data_dev3_jane_doe_boa_oct2026"
PRESENTATION = OUTPUT / "statement_style"
HEADERS = ("date", "description", "amount", "account", "transaction_id")


def main() -> None:
    rng = random.Random(20261003)
    merchants = (
        ("BANK OF AMERICA ATM #001", -80, -20),
        ("Whole Foods Market", -145, -42),
        ("Starbucks", -18, -5),
        ("Amazon", -180, -18),
        ("Uber", -42, -12),
        ("Target", -110, -25),
        ("Blue Bottle Coffee", -16, -6),
        ("Northstar Design Payroll", 4200, 3600),
        ("Transfer to Savings", -500, -500),
    )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PRESENTATION.mkdir(parents=True, exist_ok=True)
    start = date(2026, 10, 1)
    for statement_number in range(1, 21):
        rows = []
        for row_number in range(1, 16):
            description, high, low = merchants[(statement_number + row_number) % len(merchants)]
            day = 1 + ((statement_number * 3 + row_number * 5) % 30)
            amount = high if high == low else round(rng.uniform(low, high), 2)
            rows.append({
                "date": (start + timedelta(days=day - 1)).isoformat(),
                "description": description,
                "amount": f"{amount:.2f}",
                "account": "Checking",
                "transaction_id": f"JANE-BOA-2026-10-{statement_number:02d}-{row_number:03d}",
            })
        path = OUTPUT / f"statement_2026_10_{statement_number:02d}.csv"
        with path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=HEADERS)
            writer.writeheader()
            writer.writerows(rows)
        income = sum(float(row["amount"]) for row in rows if float(row["amount"]) > 0)
        debits = sum(-float(row["amount"]) for row in rows if float(row["amount"]) < 0)
        statement = PRESENTATION / f"bank_of_america_style_statement_2026_10_{statement_number:02d}.txt"
        with statement.open("w", encoding="utf-8") as output:
            output.write("BANK OF AMERICA — FICTIONAL TEST STATEMENT\n")
            output.write("This document is synthetic and is not an official Bank of America statement.\n")
            output.write("=" * 76 + "\n")
            output.write("Account holder: Jane Doe\n")
            output.write("Account type: Advantage Banking Checking (fictional label)\n")
            output.write("Account number: XXXXXXXX4821 (fictional)\n")
            output.write("Statement period: October 1, 2026 – October 31, 2026\n")
            output.write(f"Statement number: {statement_number:02d} of 20\n")
            output.write("=" * 76 + "\n")
            output.write("ACCOUNT SUMMARY\n")
            output.write(f"Total credits:                 ${income:,.2f}\n")
            output.write(f"Total debits:                 -${debits:,.2f}\n")
            output.write(f"Net activity:                 ${income - debits:,.2f}\n")
            output.write("Beginning/ending balance:     Not represented in this synthetic fixture\n")
            output.write("=" * 76 + "\n")
            output.write("TRANSACTION DETAIL\n")
            output.write(f"{'DATE':<12} {'DESCRIPTION':<32} {'AMOUNT':>12}  {'REFERENCE':<20}\n")
            output.write("-" * 76 + "\n")
            for row in rows:
                output.write(f"{row['date']:<12} {row['description'][:32]:<32} {row['amount']:>12}  {row['transaction_id']:<20}\n")
            output.write("=" * 76 + "\n")
            output.write("Fictional Compass test data. No real bank, customer, account, or routing information.\n")
    print(f"Generated 20 fictional statements in {OUTPUT}")


if __name__ == "__main__":
    main()

