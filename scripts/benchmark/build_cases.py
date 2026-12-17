"""Ticket 18 - CMP-1126-D2-01: the benchmark's answer key.

Builds cases.json: 100 money questions and their expected answers.

INDEPENDENT ON PURPOSE. This file must never import compass/. It reads the raw CSVs with the
standard library and applies docs/money-conventions.md itself, so a pass means two separate
implementations agree. (tests/python/test_benchmark.py checks the import rule.)

Two labels per description:
  TRUTH     what the row really is. Decides "expected", which decides pass/fail.
  IMPORTED  what the CSV importer labels it today, when that differs. Only used for
            "expected_current_rule", which tells an import-rule gap apart from a math bug.

  python scripts/benchmark/build_cases.py            rewrite cases.json
  python scripts/benchmark/build_cases.py --check    exit 1 if cases.json is out of date
  --repo PATH     repo holding the 22 statements (default: this file's repo)
  --pivot PATH    also write a month x merchant table, to check by hand in Excel

Case IDs are permanent. Append new cases at the end; never reorder or renumber.
"""

import argparse
import csv
import json
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXTRA_DIR = HERE.parent / "synthetic_data_dev2" / "benchmark_extra"
BASE_REL = Path("scripts/synthetic_data_dev2/synthetic_bank_statements_dev2")
CASES_PATH = HERE / "cases.json"

# description -> (merchant, type, category)
TRUTH = {
    "Starbucks": ("Starbucks", "expense", "Restaurants"),
    "Amazon": ("Amazon", "expense", "Shopping"),
    "Uber": ("Uber", "expense", "Transportation"),
    "Whole Foods": ("Whole Foods", "expense", "Groceries"),
    "Tech Corp Payroll": ("Tech Corp Payroll", "income", "Income"),
    "Transfer to Savings": ("Transfer to Savings", "transfer", "Transfer"),
    "SHOPRITE": ("ShopRite", "expense", "Groceries"),
    "SHOPRITE RETURN": ("ShopRite", "refund", "Groceries"),
    "AMAZON": ("Amazon", "expense", "Shopping"),
    "AMAZON REFUND": ("Amazon", "refund", "Shopping"),
    "PAYROLL": ("PAYROLL", "income", "Income"),
    "SAVINGS TRANSFER": ("SAVINGS TRANSFER", "transfer", "Transfer"),
    "STARBUCKS": ("STARBUCKS", "expense", "Restaurants"),
    "NETFLIX": ("NETFLIX", "expense", "Subscriptions"),
    "SPOTIFY": ("SPOTIFY", "expense", "Subscriptions"),
    "VERIZON": ("VERIZON", "expense", "Phone"),
    "GEICO": ("GEICO", "expense", "Insurance"),
    "CVS PHARMACY": ("CVS PHARMACY", "expense", "Health"),
    "SHELL GAS": ("SHELL GAS", "expense", "Transportation"),
    "PLANET FITNESS": ("PLANET FITNESS", "expense", "Fitness"),
    "ALDI": ("ALDI", "expense", "Groceries"),
    # Nobody can tell what these are from the statement alone, so unknown IS the truth.
    "ZELLE PAYMENT 8821": ("ZELLE PAYMENT 8821", "unknown", "Uncategorized"),
    "CHECK 1042": ("CHECK 1042", "unknown", "Uncategorized"),
    "ACH CREDIT 5567": ("ACH CREDIT 5567", "unknown", "Uncategorized"),
}
# Rows the importer cannot label today (compass/classification.py has no matching rule).
IMPORTED = {d: ("unknown", "Uncategorized")
            for d in ("Uber", "Whole Foods", "Transfer to Savings", "AMAZON REFUND")}

# Merchant aliases and coverage the runner adds after import. CSV import creates neither, so the
# benchmark declares them instead of hiding them.
EXTRA_ALIASES = {"SHOPRITE%": "ShopRite", "AMAZON%": "Amazon"}
EXTRA_COVERAGE = {"benchmark_extra_2027.csv": ["2027-01-01", "2027-06-06"]}


# --- reading the raw CSVs --------------------------------------------------------------------

def cents(text):
    value = Decimal(text) * 100
    if value != value.to_integral_value():
        raise ValueError(f"more than 2 decimals: {text}")
    return int(value)


def read_rows(folder):
    rows = []
    for path in sorted(folder.glob("*.csv")):
        with path.open(encoding="utf-8-sig", newline="") as source:
            for raw in csv.DictReader(source):
                merchant, kind, category = TRUTH[raw["description"]]
                rows.append({"file": path.name, "id": raw["transaction_id"], "date": raw["date"],
                             "description": raw["description"], "cents": cents(raw["amount"]),
                             "merchant": merchant, "kind": kind, "category": category})
    return rows


def as_imported(rows):
    out = []
    for row in rows:
        kind, category = IMPORTED.get(row["description"], (row["kind"], row["category"]))
        out.append({**row, "kind": kind, "category": category})
    return out


# --- the money rules, written from docs/money-conventions.md ---------------------------------

def half_up(value, step):
    return value.quantize(Decimal(step), ROUND_HALF_UP)


def pick(rows, start, end, merchant=None, category=None):
    return [r for r in rows if start <= r["date"] < end
            and merchant in (None, r["merchant"]) and category in (None, r["category"])]


def net_spend(rows):
    return -sum(r["cents"] for r in rows if r["kind"] in ("expense", "refund"))


def left_out(rows, kinds):
    return dict(sorted(Counter(r["kind"] for r in rows if r["kind"] in kinds).items()))


def summary(rows, group, start, end, merchant=None, category=None):
    rows = pick(rows, start, end, merchant, category)
    buys = [r["cents"] for r in rows if r["kind"] == "expense"]
    backs = [r["cents"] for r in rows if r["kind"] == "refund"]
    groups = defaultdict(list)
    for r in rows:
        if r["kind"] in ("expense", "refund"):
            groups[r[group]].append(r)
    lines = sorted(([k, net_spend(v)] for k, v in groups.items()), key=lambda x: (-x[1], x[0]))
    return {"total_spending_cents": net_spend(rows), "gross_expense_cents": -sum(buys),
            "refunds_cents": sum(backs), "expense_count": len(buys), "refund_count": len(backs),
            "average_expense_cents": int(half_up(Decimal(-sum(buys)) / len(buys), "1")) if buys else None,
            "top_line": lines[0] if lines else None,
            "excluded": left_out(rows, ("income", "transfer", "unknown"))}


def cash_flow(rows, start, end):
    rows = pick(rows, start, end)
    income = [r["cents"] for r in rows if r["kind"] == "income"]
    return {"income_cents": sum(income), "income_count": len(income), "spending_cents": net_spend(rows),
            "net_cents": sum(income) - net_spend(rows), "excluded": left_out(rows, ("transfer", "unknown"))}


def status_of(rows, windows, start, end):
    """full / partial / unknown / missing. Windows are contiguous in this data set."""
    hit = [w for w in windows if w[0] < end and w[1] > start]
    if not hit:
        return "unknown" if pick(rows, start, end) else "missing"
    return "full" if min(w[0] for w in hit) <= start and max(w[1] for w in hit) >= end else "partial"


WARNINGS = {"missing": "missing_period", "partial": "partial_period", "unknown": "unverified_period"}


def warn(statuses, no_baseline=False):
    found = {WARNINGS[s] for s in statuses if s in WARNINGS} | ({"no_baseline"} if no_baseline else set())
    return [w for w in ("missing_period", "partial_period", "unverified_period", "no_baseline") if w in found]


def compare(rows, windows, a, b, scope="all", name=None):
    only = {} if scope == "all" else {scope: name}
    sa, sb = status_of(rows, windows, *a), status_of(rows, windows, *b)
    ta = None if sa == "missing" else net_spend(pick(rows, *a, **only))
    tb = None if sb == "missing" else net_spend(pick(rows, *b, **only))
    known = ta is not None and tb is not None
    return {"a_status": sa, "a_total_cents": ta, "b_status": sb, "b_total_cents": tb,
            "delta_cents": tb - ta if known else None,
            "pct_change": str(half_up(Decimal(tb - ta) * 100 / abs(ta), "0.1")) if known and ta else None,
            "warnings": warn([sa, sb], known and ta == 0)}


def month(text):
    """'2026-10' -> ('2026-10-01', '2026-11-01')"""
    y, m = map(int, text.split("-"))
    return f"{y:04d}-{m:02d}-01", f"{y + m // 12:04d}-{m % 12 + 1:02d}-01"


def trend(rows, windows, category, end_month, months):
    last = int(end_month[:4]) * 12 + int(end_month[5:7]) - 1
    keys = [f"{n // 12:04d}-{n % 12 + 1:02d}" for n in range(last - months + 1, last + 1)]
    statuses = [status_of(rows, windows, *month(k)) for k in keys]
    totals = [None if s == "missing" else net_spend(pick(rows, *month(k), category=category))
              for k, s in zip(keys, statuses)]
    return {"months": keys, "statuses": statuses, "totals": totals, "warnings": warn(statuses)}


def listing(rows, start, end, merchant=None, category=None):
    rows = pick(rows, start, end, merchant, category)
    return {"count": len(rows), "net_cents": sum(r["cents"] for r in rows),
            "types": dict(sorted(Counter(r["kind"] for r in rows).items()))}


def what_if(rows, month_, field, entity, k, weeks):
    buys = [r["cents"] for r in pick(rows, *month(month_), **{field: entity}) if r["kind"] == "expense"]
    if not buys:
        return {"status": "no_data"}
    average = int(half_up(Decimal(-sum(buys)) / len(buys), "1"))
    return {"status": "ok", "average_cents": average, "based_on": len(buys), "change_cents": average * k * weeks}


def guess(rows, windows, month_, guess_cents, category=None):
    status = status_of(rows, windows, *month(month_))
    if status != "full":
        return {"status": "not_offered",
                "reason": {"missing": "no_data", "partial": "partial_month", "unknown": "no_coverage"}[status]}
    actual = net_spend(pick(rows, *month(month_), category=category))
    if actual < 0:
        return {"status": "not_offered", "reason": "net_refund"}
    off = abs(guess_cents - actual)
    return {"status": "ok", "actual_cents": actual, "abs_error_cents": off,
            "rel_error_pct": str(half_up(Decimal(off) * 100 / actual, "0.1"))}


# --- the 100 cases ---------------------------------------------------------------------------

def base_coverage(rows):
    """Each statement covers its whole calendar month: statement_2026_10.csv -> October 2026."""
    return {name: list(month(name[10:17].replace("_", "-"))) for name in sorted({r["file"] for r in rows})}


def build(repo):
    data = {"base": read_rows(repo / BASE_REL), "extra": read_rows(EXTRA_DIR)}
    cases = []

    def solve(source, tool, args, windows, corrections):
        rows = [dict(r) for r in source]
        original = {r["id"]: r for r in source}
        for step in corrections:
            for r in rows:
                if r["id"] in step["ids"]:
                    new = original[r["id"]] if step["kind"] == "restore" else step
                    r.update(kind=new["kind"], category=new["category"])
        if tool in ("merchant_summary", "category_summary"):
            return summary(rows, tool.split("_")[0], **args)
        if tool == "net_cash_flow":
            return cash_flow(rows, **args)
        if tool == "get_transactions":
            return listing(rows, **args)
        if tool == "compare_periods":
            return compare(rows, windows, **args)
        if tool == "category_trend":
            return trend(rows, windows, **args)
        if tool == "what_if":
            return what_if(rows, args["month"], args["entity_field"], args["entity"], args["k"], args["weeks"])
        return guess(rows, windows, args["month"], cents(args["guess"].lstrip("$")), args.get("category"))

    def add(group, tool, keys, note, *, db="base", coverage=False, fix=(), error=None, **args):
        """coverage=True: use the base database whose months are marked fully covered."""
        case = {"id": f"B{len(cases) + 1:03d}", "category": group, "tool": tool, "data": db, "args": args}
        if coverage:
            case["coverage"] = "full_months"
        if fix:
            case["corrections"] = list(fix)
        if error:
            case["expected"] = error
        else:
            windows = (list(EXTRA_COVERAGE.values()) if db == "extra"
                       else list(base_coverage(data["base"]).values()) if coverage else [])

            def answer(source):
                full = solve(source, tool, args, windows, fix)
                # A "no_data" or "not_offered" answer has no amounts, so keep all of it.
                return {k: full[k] for k in (keys if full.get("status", "ok") == "ok" else full)}

            case["expected"] = answer(data[db])
            current = answer(as_imported(data[db]))
            if current != case["expected"]:
                case["expected_current_rule"] = current
        case["note"] = note
        cases.append(case)

    def span(a, b=None):
        start, end = month(a)
        return {"start": start, "end": month(b)[1] if b else end}

    def ids(description, month_, count=None):
        return [r["id"] for r in pick(data["base"], *month(month_)) if r["description"] == description][:count]

    total, stats = ["total_spending_cents"], ["total_spending_cents", "expense_count", "average_expense_cents"]
    x = {"db": "extra"}

    # Monthly totals (15)
    for m in ("2025-01", "2025-05", "2025-12", "2026-04", "2026-10"):
        add("monthly_totals", "net_cash_flow", ["income_cents", "income_count"], f"Income in {m}", **span(m))
    for m in ("2025-03", "2025-06", "2025-10", "2026-02", "2026-08"):
        add("monthly_totals", "category_summary", total, f"All spending in {m}", **span(m))
    for m in ("2025-02", "2025-09", "2026-01", "2026-06", "2026-09"):
        add("monthly_totals", "net_cash_flow", ["income_cents", "spending_cents", "net_cents"],
            f"Net cash flow in {m}", **span(m))

    # Merchant totals (10)
    for name, m in (("Starbucks", "2026-10"), ("Starbucks", "2025-09"), ("Starbucks", "2026-03"),
                    ("Amazon", "2025-06"), ("Amazon", "2026-01"), ("Amazon", "2026-04"),
                    ("Uber", "2026-07"), ("Whole Foods", "2025-08")):
        add("merchant_totals", "merchant_summary", stats, f"{name} in {m}: total, count, average",
            merchant=name, **span(m))
    for name in ("Starbucks", "Uber"):
        add("merchant_totals", "merchant_summary", stats, f"{name} over 2025 (a question may cover at most 366 days)",
            merchant=name, **span("2025-01", "2025-12"))

    # Category totals (10)
    for name, m in (("Restaurants", "2025-07"), ("Restaurants", "2026-05"), ("Shopping", "2025-03"),
                    ("Shopping", "2026-06"), ("Transportation", "2025-12"), ("Groceries", "2026-08")):
        add("category_totals", "category_summary", ["total_spending_cents", "expense_count"],
            f"{name} in {m}", category=name, **span(m))
    for name in ("Restaurants", "Shopping"):
        add("category_totals", "category_summary", total, f"{name} in 2025", category=name,
            **span("2025-01", "2025-12"))
    for m in ("2025-07", "2026-09"):
        add("category_totals", "category_summary", ["top_line"], f"Biggest category in {m}", **span(m))

    # Refunds (10)
    r = ["total_spending_cents", "gross_expense_cents", "refunds_cents"]
    add("refunds", "merchant_summary", r, "$82.45 order and $12.45 return, same month",
        merchant="ShopRite", **x, **span("2027-01"))
    add("refunds", "merchant_summary", ["average_expense_cents", "expense_count", "refund_count"],
        "A refund is not a visit and does not lower the average purchase", merchant="ShopRite", **x, **span("2027-01"))
    add("refunds", "merchant_summary", r, "Net refund month: $30.00 back, $10.00 spent",
        merchant="ShopRite", **x, **span("2027-02"))
    add("refunds", "category_summary", r + ["average_expense_cents"], "Only a refund, no purchase: average is None, not 0",
        category="Groceries", **x, **span("2027-03"))
    add("refunds", "category_summary", total, "The whole month is a net refund", **x, **span("2027-03"))
    add("refunds", "net_cash_flow", ["income_cents", "spending_cents", "net_cents"],
        "A refund lowers spending; it is not income", **x, **span("2027-03"))
    add("refunds", "merchant_summary", r, "Purchases and later-month refunds net over the quarter",
        merchant="ShopRite", **x, **span("2027-01", "2027-03"))
    add("refunds", "merchant_summary", r, "$40.00 Amazon order and $15.00 Amazon refund",
        merchant="Amazon", **x, **span("2027-01"))
    add("refunds", "category_summary", ["total_spending_cents", "refund_count"], "The Amazon refund nets against Shopping",
        category="Shopping", **x, **span("2027-01"))
    add("refunds", "compare_periods", ["a_total_cents", "b_total_cents", "delta_cents", "pct_change"],
        "Negative baseline: the percent divides by its absolute value", scope="category", name="Groceries",
        a=list(month("2027-02")), b=list(month("2027-06")), **x)

    # Transfers (10)
    for m in ("2025-05", "2025-12", "2026-04", "2026-07", "2026-10"):
        add("transfers", "net_cash_flow", ["excluded"], f"'Transfer to Savings' rows in {m} are listed as transfers", **span(m))
    add("transfers", "net_cash_flow", ["income_cents", "excluded"], "The incoming half of a transfer is not income",
        **x, **span("2027-01"))
    add("transfers", "category_summary", ["total_spending_cents", "excluded"], "An outgoing transfer is not spending",
        **x, **span("2027-03"))
    add("transfers", "net_cash_flow", ["income_cents", "spending_cents", "net_cents", "excluded"],
        "A day with only a transfer pair has zero cash flow", start="2027-01-30", end="2027-01-31", **x)
    add("transfers", "get_transactions", ["count", "net_cents", "types"], "Both halves are still visible and sum to zero",
        category="Transfer", **x, **span("2027-01"))
    add("transfers", "merchant_summary", stats, "Asking for the transfer as a merchant gives no spending",
        merchant="SAVINGS TRANSFER", **x, **span("2027-03"))

    # Unknown rows (8)
    add("unknown_rows", "category_summary", ["total_spending_cents", "excluded"], "Zelle and a check are excluded and listed",
        **x, **span("2027-02"))
    add("unknown_rows", "net_cash_flow", ["net_cents", "excluded"], "Unknown rows stay out of cash flow", **x, **span("2027-02"))
    add("unknown_rows", "net_cash_flow", ["income_cents", "excluded"], "An unknown credit is not income", **x, **span("2027-05"))
    add("unknown_rows", "merchant_summary", ["total_spending_cents", "excluded"], "One unknown row: no spending, but listed",
        merchant="CHECK 1042", **x, **span("2027-02"))
    add("unknown_rows", "get_transactions", ["count", "net_cents"], "Unknown rows can still be looked up",
        category="Uncategorized", **x, **span("2027-02"))
    add("unknown_rows", "category_summary", ["total_spending_cents", "average_expense_cents", "excluded"],
        "A day with only an unknown row: average is None", start="2027-02-12", end="2027-02-13", **x)
    add("unknown_rows", "net_cash_flow", ["excluded"], "Every exclusion from February to June", **x, **span("2027-02", "2027-06"))
    add("unknown_rows", "category_summary", ["excluded"], "The unknown credit is listed beside payroll", **x, **span("2027-05"))

    # Rounding (10)
    avg = ["average_expense_cents"]
    add("rounding", "merchant_summary", avg, "2001 / 2 = 1000.5, rounds up to 1001", merchant="STARBUCKS", **x, **span("2027-02"))
    add("rounding", "merchant_summary", avg, "3001 / 3 = 1000.33, rounds down", merchant="GEICO", **x, **span("2027-04"))
    add("rounding", "merchant_summary", avg, "3002 / 3 = 1000.67, rounds up", merchant="CVS PHARMACY", **x, **span("2027-04"))
    add("rounding", "merchant_summary", avg, "4386 / 4 = 1096.5 (banker's rounding would give 1096)",
        merchant="Starbucks", **span("2025-07"))
    add("rounding", "merchant_summary", avg, "12469 / 2 = 6234.5 (banker's rounding would give 6234)",
        merchant="Amazon", **span("2025-02"))
    add("rounding", "merchant_summary", avg, "2612 / 3 = 870.67, rounds up", merchant="Starbucks", **span("2025-01"))
    for name, note in (("NETFLIX", "+0.05% rounds up to 0.1"), ("SPOTIFY", "-0.05% rounds away from zero to -0.1"),
                       ("VERIZON", "+33.33% shows as 33.3")):
        add("rounding", "compare_periods", ["delta_cents", "pct_change"], note, scope="merchant", name=name,
            a=list(month("2027-04")), b=list(month("2027-05")), **x)
    add("rounding", "compare_periods", ["delta_cents", "pct_change"], "Starbucks, September to October 2026",
        scope="merchant", name="Starbucks", a=list(month("2026-09")), b=list(month("2026-10")))

    # Period boundaries (7)
    add("boundaries", "merchant_summary", total, "April 30 counts; May 1 does not", merchant="SHELL GAS", **x, **span("2027-04"))
    add("boundaries", "merchant_summary", total, "May 1 counts; April 30 does not", merchant="SHELL GAS", **x, **span("2027-05"))
    add("boundaries", "merchant_summary", total, "End date April 30 leaves April 30 out", merchant="SHELL GAS",
        start="2027-04-01", end="2027-04-30", **x)
    add("boundaries", "merchant_summary", ["total_spending_cents", "expense_count"], "Leap February includes the 29th",
        merchant="ShopRite", **x, **span("2028-02"))
    add("boundaries", "merchant_summary", ["total_spending_cents", "expense_count"],
        "December 31 counts; January 1 belongs to the next year", merchant="ShopRite", **x, **span("2027-12"))
    refused = {"error": "invalid_tool_arguments"}
    add("boundaries", "category_summary", [], "Same start and end is refused", error=refused, start="2026-10-01", end="2026-10-01")
    add("boundaries", "net_cash_flow", [], "End before start is refused", error=refused, start="2026-11-01", end="2026-10-01")

    # Missing and partial months (10)
    gap = "missing_partial"
    cmp = ["a_status", "a_total_cents", "b_status", "b_total_cents", "delta_cents", "pct_change", "warnings"]
    add(gap, "compare_periods", cmp, "Nothing imported for December 2024: None, never $0", coverage=True,
        scope="merchant", name="Starbucks", a=list(month("2024-12")), b=list(month("2025-01")))
    add(gap, "compare_periods", cmp, "Nothing imported after the last statement", coverage=True,
        scope="merchant", name="Starbucks", a=list(month("2026-10")), b=list(month("2026-11")))
    add(gap, "compare_periods", cmp, "Both months missing", coverage=True,
        a=list(month("2024-11")), b=list(month("2024-12")))
    add(gap, "compare_periods", cmp, "A covered month without Amazon is a known $0, so the drop is -100.0", coverage=True,
        scope="merchant", name="Amazon", a=list(month("2025-09")), b=list(month("2025-10")))
    add(gap, "compare_periods", cmp, "From a known $0: no baseline, so no percent", coverage=True,
        scope="merchant", name="Amazon", a=list(month("2025-10")), b=list(month("2025-11")))
    add(gap, "compare_periods", cmp, "Gym starts in May: no baseline", scope="category", name="Fitness",
        a=list(month("2027-04")), b=list(month("2027-05")), **x)
    add(gap, "compare_periods", cmp, "June data stops June 5: partial warning", scope="category", name="Subscriptions",
        a=list(month("2027-05")), b=list(month("2027-06")), **x)
    add(gap, "compare_periods", cmp, "No coverage record, as imported today: unverified warning",
        scope="merchant", name="Starbucks", a=list(month("2026-09")), b=list(month("2026-10")))
    points = ["months", "statuses", "totals", "warnings"]
    add(gap, "category_trend", points, "Trend starts before the first statement", coverage=True,
        category="Restaurants", end_month="2025-02-01", months=4)
    add(gap, "category_trend", points, "Trend ends in a partial month", category="Groceries",
        end_month="2027-06-01", months=3, **x)

    # Corrections (5), each on its own copy of the database
    coffee = [{"ids": ids("Starbucks", "2026-09", 1), "kind": "expense", "category": "Coffee"}]
    add("corrections", "category_summary", total, "One Starbucks row moved to Coffee", category="Coffee",
        fix=coffee, **span("2026-09"))
    add("corrections", "category_summary", total, "The same row leaves Restaurants", category="Restaurants",
        fix=coffee, **span("2026-09"))
    add("corrections", "merchant_summary", ["total_spending_cents", "expense_count"], "Uber rows corrected to expenses now count",
        merchant="Uber", fix=[{"ids": ids("Uber", "2026-07"), "kind": "expense", "category": "Transportation"}], **span("2026-07"))
    add("corrections", "merchant_summary", ["total_spending_cents", "excluded"], "An Amazon row retyped as a transfer stops counting",
        merchant="Amazon", fix=[{"ids": ids("Amazon", "2026-04", 1), "kind": "transfer", "category": "Transfer"}], **span("2026-04"))
    add("corrections", "category_summary", total, "Restoring the original label restores the total", category="Restaurants",
        fix=coffee + [{"ids": coffee[0]["ids"], "kind": "restore"}], **span("2026-09"))

    # What If? and Guess the Damage (5)
    saved = ["status", "average_cents", "based_on", "change_cents"]
    played = ["status", "actual_cents", "abs_error_cents", "rel_error_pct"]
    add("what_if_guess", "what_if", saved, "2 fewer Starbucks a week for 4 weeks", month="2026-10",
        entity_field="merchant", entity="Starbucks", k=2, weeks=4)
    add("what_if_guess", "what_if", saved, "No Amazon in October 2025: no data, not $0", month="2025-10",
        entity_field="merchant", entity="Amazon", k=1, weeks=4)
    add("what_if_guess", "guess", played, "Guess $60 for Restaurants", month="2026-10", category="Restaurants",
        guess="$60", coverage=True)
    add("what_if_guess", "guess", played, "A net-refund month is not offered", month="2027-03", guess="$10", **x)
    add("what_if_guess", "guess", played, "No coverage record, as imported today: not offered", month="2026-10",
        category="Restaurants", guess="$60")

    return {"ticket": "CMP-1126-D2-01", "data": "Fictional statements only.",
            "expected_from": "scripts/benchmark/build_cases.py, which never imports compass/",
            "setup": {"extra_aliases": EXTRA_ALIASES, "extra_coverage": EXTRA_COVERAGE,
                      "base_coverage": base_coverage(data["base"])},
            "cases": cases}


def render(built):
    """One case per line, so a changed answer is a one-line diff."""
    head = {k: v for k, v in built.items() if k != "cases"}
    lines = ",\n".join("    " + json.dumps(c, ensure_ascii=False) for c in built["cases"])
    return json.dumps(head, indent=2, ensure_ascii=False)[:-2] + ',\n  "cases": [\n' + lines + "\n  ]\n}\n"


def write_pivot(repo, path):
    rows = read_rows(repo / BASE_REL) + read_rows(EXTRA_DIR)
    names = sorted({r["merchant"] for r in rows})
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["month"] + [f"{n} ({part})" for n in names for part in ("sum", "rows")])
        for m in sorted({r["date"][:7] for r in rows}):
            cells = []
            for n in names:
                found = [r["cents"] for r in pick(rows, *month(m), merchant=n)]
                cells += [Decimal(sum(found)) / 100, len(found)]
            writer.writerow([m] + cells)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the finance benchmark's cases.json.")
    parser.add_argument("--repo", type=Path, default=HERE.parents[1])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--pivot", type=Path)
    args = parser.parse_args(argv)
    text = render(build(args.repo))
    if args.pivot:
        write_pivot(args.repo, args.pivot)
    if args.check:
        same = CASES_PATH.read_text(encoding="utf-8") == text
        print("cases.json is up to date" if same else "cases.json is out of date; run build_cases.py")
        return 0 if same else 1
    CASES_PATH.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {len(json.loads(text)['cases'])} cases -> {CASES_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
