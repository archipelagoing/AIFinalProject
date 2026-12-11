"""Generate clearly fictional, statement-shaped Jane Doe 2026 fixtures."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "characters" / "JaneDoe" / "synthetic_data_dev3_jane_doe_boa_2026"
CSV_DIR = OUTPUT / "csv"
STATEMENT_DIR = OUTPUT / "statement_style"
HEADERS = ("date", "description", "amount", "account", "transaction_id")


def money(value: float) -> str:
    return f"{value:.2f}"


def main() -> None:
    rng = random.Random(20260126)
    merchants = (
        ("Oakview Apartments RENT", -1500.00, -1500.00),
        ("Northstar Design Payroll", 4050.00, 4050.00),
        ("Northstar Design Payroll", 4050.00, 4050.00),
        ("Whole Foods Market", -155, -42),
        ("Target", -115, -22),
        ("Amazon", -165, -18),
        ("Taco Bell", -19, -9),
        ("Amazon", -165, -18),
        ("Taco Bell", -19, -9),
        ("Taco Bell", -19, -9), ("Taco Bell", -19, -9),
        ("Taco Bell", -19, -9), ("Taco Bell", -19, -9),
        ("Taco Bell", -19, -9), ("Taco Bell", -19, -9),
        ("Circle K Fuel — Hyundai Elantra", -54.56, -54.56),
        ("Circle K Fuel — Hyundai Elantra", -54.56, -54.56),
        ("Circle K Fuel — Hyundai Elantra", -54.56, -54.56),
        ("Uber", -45, -12),
        ("Blue Bottle Coffee", -17, -5),
        ("Bank of America ATM #001", -80, -20),
        ("Duke Energy", -145, -110),
        ("Spectrum Internet", -85, -85),
        ("T-Mobile", -92, -92),
        ("Transfer to Savings", -450, -450),
    )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    CSV_DIR.mkdir(exist_ok=True)
    STATEMENT_DIR.mkdir(exist_ok=True)
    for month in range(1, 13):
        rows = []
        # Every month has a recurring rent payment on the first business-like day,
        # two payroll credits, and varied fictional day-to-day activity.
        for index, (description, high, low) in enumerate(merchants):
            if description == "Northstar Design Payroll" and index == 2:
                day = 15
            elif description == "Northstar Design Payroll":
                day = 1
            elif description == "Oakview Apartments RENT":
                day = 3
            else:
                day = 4 + ((month * 7 + index * 3) % 25)
            amount = high if high == low else round(rng.uniform(low, high), 2)
            rows.append({
                "date": date(2026, month, day).isoformat(),
                "description": description,
                "amount": money(amount),
                "account": "Checking",
                "transaction_id": f"JANE-BOA-2026-{month:02d}-{index:03d}",
            })
        healthcare = {
            2: [("Atrium Health Primary Care Copay", -30.00, 12)],
            4: [("Atrium Health Cardiology Copay", -50.00, 18)],
            6: [("Charlotte Oral Surgery — Wisdom Teeth", -400.00, 12),
                ("Charlotte Oral Surgery Follow-up Copay", -30.00, 26)],
            10: [("Atrium Health Annual Physical Copay", -30.00, 16)],
        }
        for offset, (description, amount, day) in enumerate(healthcare.get(month, []), start=1):
            rows.append({
                "date": date(2026, month, day).isoformat(),
                "description": description,
                "amount": money(amount),
                "account": "Checking",
                "transaction_id": f"JANE-BOA-2026-{month:02d}-MED{offset:02d}",
            })
        rows.sort(key=lambda row: row["date"])
        csv_path = CSV_DIR / f"JaneDoe_statement_2026_{month:02d}.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=HEADERS)
            writer.writeheader()
            writer.writerows(rows)
        credits = sum(float(row["amount"]) for row in rows if float(row["amount"]) > 0)
        debits = -sum(float(row["amount"]) for row in rows if float(row["amount"]) < 0)
        txt_path = STATEMENT_DIR / f"JaneDoe_bank_of_america_style_statement_2026_{month:02d}.txt"
        with txt_path.open("w", encoding="utf-8") as output:
            month_name = date(2026, month, 1).strftime("%B")
            output.write("BANK OF AMERICA — FICTIONAL TEST STATEMENT\n")
            output.write("Synthetic document; not an official Bank of America statement.\n")
            output.write("=" * 78 + "\n")
            output.write("Your checking account\nAccount holder: Jane Doe\n")
            output.write("Account type: Advantage Banking Checking (fictional label)\n")
            output.write("Account number: XXXXXXXX4821 (fictional)\n")
            output.write(f"Statement period: {month_name} 1, 2026 – {month_name} {date(2026, month, 28).day if month == 2 else 30 if month in (4, 6, 9, 11) else 31}, 2026\n")
            output.write("=" * 78 + "\nACCOUNT SUMMARY\n")
            output.write(f"Deposits and other additions:  ${credits:,.2f}\n")
            output.write(f"ATM/debit card and other debits: -${debits:,.2f}\n")
            output.write(f"Net activity:                  ${credits - debits:,.2f}\n")
            output.write("Beginning/ending balance:      Not represented in this synthetic fixture\n")
            output.write("=" * 78 + "\nDEPOSITS AND OTHER ADDITIONS\n")
            output.write(f"{'DATE':<12} {'DESCRIPTION':<38} {'AMOUNT':>12}\n" + "-" * 78 + "\n")
            for row in rows:
                if float(row["amount"]) > 0:
                    output.write(f"{row['date']:<12} {row['description']:<38} {row['amount']:>12}\n")
            output.write("=" * 78 + "\nWITHDRAWALS AND OTHER SUBTRACTIONS\n")
            output.write(f"{'DATE':<12} {'DESCRIPTION':<38} {'AMOUNT':>12}\n" + "-" * 78 + "\n")
            for row in rows:
                if float(row["amount"]) < 0:
                    output.write(f"{row['date']:<12} {row['description']:<38} {row['amount']:>12}\n")
            output.write("=" * 78 + "\nFictional Compass test data. No real bank, customer, account, or routing information.\n")
    print(f"Generated 12 fictional 2026 statements in {OUTPUT}")


if __name__ == "__main__":
    main()

