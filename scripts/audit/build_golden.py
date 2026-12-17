"""Ticket 23 - CMP-1128-D2-03: golden values for the fictional demo statements.

Independent of the app on purpose: standard library only, nothing from compass/ or docs/*.js.
Amounts come from the two demo CSVs; types and categories come from the hand-written labels in
fixtures/synthetic_ground_truth.csv, not from the import rules. All money is integer cents.

Run from the repository root: python scripts/audit/build_golden.py   (writes docs/audit/golden_demo.json)
"""

import csv
import json
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATEMENTS = ("synthetic_checking_2026_Jan-Jun.csv", "synthetic_savings_2026_Jan-Jun.csv")
OUTPUT = ROOT / "docs" / "audit" / "golden_demo.json"

# The audit's correction step: the only unresolved row in the demo becomes an expense.
CORRECTION = {"transaction_id": "T0164", "type": "expense", "category": "Cash"}
# What If? inputs typed during the audit (same rent example as docs/tests/expected-totals.json).
NEW_RENT_CENTS = 147500
FEWER_PER_WEEK, WEEKS = 2, 4            # defaults of "What If? fewer purchases" on Home


def cents(text):
    return int(Decimal(text) * 100)


def rounded(numerator, denominator):
    return int((Decimal(numerator) / denominator).quantize(Decimal(1), ROUND_HALF_UP))


def read_rows(correction=None):
    with (ROOT / "fixtures" / "synthetic_ground_truth.csv").open(encoding="utf-8", newline="") as source:
        labels = {r["transaction_id"]: (r["expected_type"], r["expected_category"]) for r in csv.DictReader(source)}
    if correction:
        labels[correction["transaction_id"]] = (correction["type"], correction["category"])
    rows = []
    for name in STATEMENTS:
        with (ROOT / "fixtures" / name).open(encoding="utf-8", newline="") as source:
            for r in csv.DictReader(source):
                kind, category = labels[r["transaction_id"]]
                rows.append({"id": r["transaction_id"], "date": r["date"], "name": r["description"],
                             "cents": cents(r["amount"]), "type": kind, "category": category})
    return rows


def working(values):
    """The sum behind a total, so a reviewer can check it with a calculator: '47.04 + 26.71 - 24.99'."""
    text = " ".join(f"{'-' if v < 0 else '+'} {abs(v) // 100}.{abs(v) % 100:02}" for v in values)
    return text.removeprefix("+ ")


def group(rows, field):
    """Net spending per merchant or category. The average uses purchases only, never refunds."""
    found = defaultdict(list)
    for r in rows:
        found[r[field]].append(r)
    result = {}
    for name, members in found.items():
        bought = [-r["cents"] for r in members if r["type"] == "expense"]
        result[name] = {"net": -sum(r["cents"] for r in members), "purchases": len(bought),
                        "refunds": len(members) - len(bought),
                        "average": rounded(sum(bought), len(bought)) if bought else None,
                        "working": working([-r["cents"] for r in members])}
    return dict(sorted(result.items(), key=lambda item: (-item[1]["net"], item[0])))


def month_values(rows, month):
    rows = sorted((r for r in rows if r["date"].startswith(month)), key=lambda r: (r["date"], r["id"]))
    of = {kind: [r for r in rows if r["type"] == kind] for kind in ("income", "expense", "refund", "transfer", "unknown")}
    spending = [r for r in rows if r["type"] in ("expense", "refund")]
    income, gross = sum(r["cents"] for r in of["income"]), -sum(r["cents"] for r in of["expense"])
    refunds = sum(r["cents"] for r in of["refund"])
    daily = defaultdict(int)
    for r in spending:
        daily[r["date"]] -= r["cents"]
    running, total = {}, 0
    for day in sorted(daily):
        total += daily[day]
        running[day] = total
    ranked = sorted(of["expense"], key=lambda r: (r["cents"], r["date"], r["id"]))
    sources = defaultdict(int)
    for r in of["income"]:
        sources[r["name"]] += r["cents"]
    categories = group(spending, "category")
    active = min(categories, key=lambda c: (-categories[c]["purchases"] - categories[c]["refunds"], -categories[c]["net"], c))
    first = min(r["name"] for r in of["expense"])     # Home opens "fewer purchases" on the first merchant A-Z
    average = group(spending, "name")[first]["average"]
    rent = -next(r["cents"] for r in of["expense"] if "RENT" in r["name"])
    return {
        "rows": len(rows), "first_day": rows[0]["date"], "last_day": rows[-1]["date"],
        "income": income, "gross_expenses": gross, "refunds": refunds, "net_spending": gross - refunds,
        "surplus": income - gross + refunds, "average_purchase": rounded(gross, len(of["expense"])),
        "counts": {kind: len(members) for kind, members in of.items()},
        "transfers_absolute": sum(abs(r["cents"]) for r in of["transfer"]),
        "unknown_absolute": sum(abs(r["cents"]) for r in of["unknown"]),
        "categories": categories, "merchants": group(spending, "name"), "income_sources": dict(sources),
        "most_active_category": {"name": active, "rows": categories[active]["purchases"] + categories[active]["refunds"]},
        "largest": [{"id": r["id"], "name": r["name"], "cents": -r["cents"]} for r in ranked[:5]],
        "largest_five": -sum(r["cents"] for r in ranked[:5]),
        "daily": dict(sorted(daily.items())), "running": running,
        "amounts": sorted({abs(r["cents"]) for r in rows}),
        "fewer_purchases": {"merchant": first, "average": average, "saving": FEWER_PER_WEEK * average * WEEKS},
        "rent": {"existing": rent, "new": NEW_RENT_CENTS, "delta": NEW_RENT_CENTS - rent,
                 "projected": income - gross + refunds - (NEW_RENT_CENTS - rent),
                 "six_months": 6 * (income - gross + refunds - (NEW_RENT_CENTS - rent))},
    }


def build():
    def all_months(rows):
        months = {m: month_values(rows, m) for m in sorted({r["date"][:7] for r in rows})}
        previous = None
        for values in months.values():
            if previous:
                change = values["net_spending"] - previous["net_spending"]
                values["change"] = change
                values["change_tenths_pct"] = rounded(abs(change) * 1000, previous["net_spending"]) * (-1 if change < 0 else 1)
            previous = values
        return months
    before, after = all_months(read_rows()), all_months(read_rows(CORRECTION))
    return {"ticket": "CMP-1128-D2-03 Golden values for the demo statements",
            "sources": [*(f"fixtures/{name}" for name in STATEMENTS), "fixtures/synthetic_ground_truth.csv"],
            "money": "integer cents", "correction": CORRECTION,
            "before_correction": before, "after_correction": {m: v for m, v in after.items() if v != before[m]}}


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(build(), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
