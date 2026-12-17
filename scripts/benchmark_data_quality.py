"""Compute data-quality benchmark on the labeled synthetic corpus."""

import csv
import json
from pathlib import Path
from compass import db, analytics
from compass.importer import import_statement
from compass.contracts import TransactionType

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures"


def load_ground_truth() -> dict[str, dict]:
    truth = {}
    with (FIX / "synthetic_ground_truth.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            truth[row["transaction_id"]] = {
                "expected_type": row["expected_type"].strip(),
                "expected_category": row["expected_category"].strip(),
            }
    return truth


def main() -> None:
    truth = load_ground_truth()
    expected_totals = json.loads((FIX / "expected_monthly_totals.json").read_text())

    conn = db.connect(":memory:")

    imported = 0
    for name in ("synthetic_checking_2026_Jan-Jun.csv", "synthetic_savings_2026_Jan-Jun.csv"):
        data = (FIX / name).read_bytes()
        result = import_statement(conn, data, name, source_namespace="benchmark")
        imported += result.imported_rows

    rows = db.list_transactions(conn)

    # 1. Classification accuracy vs ground truth
    type_correct = 0
    category_correct = 0
    seen = 0
    for row in rows:
        sid = row.source_transaction_id
        if sid not in truth:
            continue
        seen += 1
        if row.predicted_type.value == truth[sid]["expected_type"]:
            type_correct += 1
        if row.predicted_category == truth[sid]["expected_category"]:
            category_correct += 1

    type_accuracy = type_correct / seen if seen else 0.0
    category_accuracy = category_correct / seen if seen else 0.0

    # 2. Coverage: months present and totals matching expected
    months = sorted({row.posted_date[:7] for row in rows})
    months_expected = sorted(expected_totals.keys())
    months_matched = 0
    for month in months_expected:
        summary = analytics.summarize_month(rows, month)
        exp = expected_totals[month]
        ok = (
            abs(summary.totals.income_cents / 100 - exp["income"]) < 0.01
            and abs(summary.totals.net_expenses_cents / 100 - exp["expenses_net_of_refunds"]) < 0.01
            and abs(summary.totals.surplus_cents / 100 - exp["surplus_before_transfers_and_unknown"]) < 0.01
        )
        if ok:
            months_matched += 1
    coverage = months_matched / len(months_expected) if months_expected else 0.0

    # 3. Correction success: change one transaction category, verify it persists
    target = next(r for r in rows if r.source_transaction_id in truth)
    original_cat = target.effective_category
    db.correct_classification(conn, target.id, TransactionType.EXPENSE, "BenchmarkCategory")
    updated = db.get_transaction(conn, target.id)
    correction_ok = updated.effective_category == "BenchmarkCategory" and updated.has_correction
    # restore so DB stays clean
    db.restore_classification(conn, target.id)

    benchmark = {
        "imported_rows": imported,
        "ground_truth_rows": seen,
        "type_accuracy": round(type_accuracy, 4),
        "category_accuracy": round(category_accuracy, 4),
        "months_expected": len(months_expected),
        "months_present": len(months),
        "months_matched_expected_totals": months_matched,
        "coverage": round(coverage, 4),
        "correction_success": correction_ok,
        "correction_original_category": original_cat,
    }

    chart = {
        "labels": ["Type accuracy", "Category accuracy", "Coverage"],
        "values": [
            round(type_accuracy * 100, 2),
            round(category_accuracy * 100, 2),
            round(coverage * 100, 2),
        ],
    }

    print("--- TICKET 21: DATA QUALITY BENCHMARK ---")
    print(json.dumps(benchmark, indent=2))
    print("\n--- CHART-READY DATA ---")
    print(json.dumps(chart, indent=2))

    assert benchmark["imported_rows"] > 0
    assert benchmark["type_accuracy"] > 0
    assert benchmark["coverage"] == 1.0
    assert benchmark["correction_success"] is True

    print("\n--- ACCEPTANCE PASSED: Benchmark and UI chart data exported ---")


if __name__ == "__main__":
    main()