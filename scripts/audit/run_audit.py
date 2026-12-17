"""Ticket 23 - CMP-1128-D2-03: compares every recorded screen value with its golden value.

Reads   docs/audit/golden_demo.json            build_golden.py       (worked out without the app)
        docs/audit/displayed_streamlit.json    collect_displayed.py  (what app.py showed)
        docs/audit/displayed_browser.json      collect_browser.mjs   (what the demo and dashboard showed)
Writes  docs/audit/final_audit.md              the audit table and sign-off
        docs/audit/dev1_recheck.md             the same list without any values, for Dev 1's own check

Run from the repository root: python scripts/audit/run_audit.py   (--collect records the screens again first)
Exits 1 if a value does not match and is not on the OPEN list below.
"""

import argparse
import json
import math
import re
import subprocess
import sys
from collections import namedtuple
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "docs" / "audit"
DATA = ROOT / "docs" / "data"
sys.path.insert(0, str(Path(__file__).parent))

import build_golden  # noqa: E402

MONTH_NAMES = ("January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December")
FLOW = "2026-06"
GUESS = 200000                              # the $2,000.00 estimate both collectors type in
STATEMENTS = "statements + labels"          # golden_demo.json
LARGEST = "What was my largest expense in June 2026?"

# A mismatch the team knows about: (screen, element) -> why it is still open.
OPEN = {("Streamlit: Ask Compass", LARGEST):
        "The question asks for one expense, but the app adds up the 5 largest. The fix is in "
        "compass/questions.py, which Dev 3's open branch also changes."}

Row = namedtuple("Row", "step screen element shown golden source ok")


def money(cents):
    return f"{'-' if cents < 0 else ''}${abs(cents) // 100:,}.{abs(cents) % 100:02}"


def same_minus(text):
    """Compass prints both "−$5.00" and "-$5.00". They mean the same, so they compare as equal."""
    return text.replace("−", "-")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def month_name(month):
    return f"{MONTH_NAMES[int(month[5:]) - 1]} {month[:4]}"


def day(iso):
    return f"{MONTH_NAMES[int(iso[5:7]) - 1][:3]} {int(iso[8:])}"


def months_back(month, count):
    """The `count` calendar months ending with this one, oldest first."""
    last = int(month[:4]) * 12 + int(month[5:]) - 1
    return [f"{n // 12}-{n % 12 + 1:02}" for n in range(last - count + 1, last + 1)]


def percent(tenths):
    return f"{'-' if tenths < 0 else ''}{abs(tenths) // 10}.{abs(tenths) % 10}%"


class Screen:
    """The recorded items of one step and month. Each check adds one row to the audit."""

    def __init__(self, rows, items, app, step, month):
        self.rows, self.app, self.step, self.month = rows, app, step, month
        self.items = [i for i in items if i["step"] == step and i["month"] == month]
        if not self.items:
            raise SystemExit(f"Nothing was recorded for {app}, {step}, {month}. Run the collectors again.")

    def find(self, section, kind, label=None):
        return [i for i in self.items if i["section"] == section and i["kind"] == kind and label in (None, i.get("label"))]

    def check(self, screen, element, shown, golden, source=STATEMENTS):
        """Equal text means equal digits and equal format: $ sign, commas, two decimals."""
        shown = "(not found)" if shown is None else same_minus(str(shown))
        if self.month:
            element += f" ({month_name(self.month)[:3]})"
        self.rows.append(Row(self.step, f"{self.app}: {screen}", element, shown, str(golden), source, shown == str(golden)))

    def metric(self, section, label, golden, screen=None, element=None):
        found = self.find(section, "metric", label)
        self.check(screen or section, element or label, found[0]["text"] if found else None, golden)

    def contains(self, section, element, golden, near, screen=None):
        """The golden words must appear exactly in one text of the section. If they don't, the text
        holding the word `near` is reported, so the row shows what the screen really says."""
        texts = [same_minus(i["text"]) for i in self.items if i["section"] == section and i["kind"] != "metric" and "text" in i]
        found = golden if any(golden in t for t in texts) else next((t for t in texts if near in t), None)
        self.check(screen or section, element, found, golden)

    def table(self, section, element, golden, pick=tuple, first_column=None, screen=None):
        """Compares a whole table. Shows its row count if every row matches, else the first wrong row."""
        tables = [i for i in self.find(section, "table") if first_column in (None, i["columns"][0])]
        want = [tuple(map(str, r)) for r in golden]
        shown = None
        for item in tables:
            got = [tuple(same_minus(c) for c in pick(r)) for r in item["rows"]]
            if sorted(got) == sorted(want):
                shown = f"{len(got)} rows"
                break
            shown = shown or next((" / ".join(r) for r in got if r not in want), f"only {len(got)} rows")
        self.check(screen or section, element, shown, f"{len(want)} rows")

    def chart(self, screen, name, item, drawn, golden):
        """Axis rules from the Gate 6 guide, plus: the drawn values are the golden ones and fit the axis."""
        axes = [axis for layer in item["spec"].get("layer", [item["spec"]])
                for axis in (layer["encoding"].get("x"), layer["encoding"].get("y"))
                if axis and axis["type"] == "quantitative"]
        low = min(a["scale"]["domain"][0] for a in axes)
        high = max(a["scale"]["domain"][1] for a in axes)
        self.check(screen, f"{name}: $0 on the axis", "yes" if low <= 0 <= high else f"{low} to {high}", "yes", "chart rule")
        labels = [(a.get("axis") or {}).get("labelExpr", "") for a in axes]
        dollars = all("'$'" in text and ",.2f" in text for text in labels)
        self.check(screen, f"{name}: axis labels", "dollars" if dollars else "plain numbers", "dollars", "chart rule")
        # Vega-Lite draws an empty value at $0 when a mark says "invalid": null.
        kept = any(isinstance(layer["mark"], dict) and layer["mark"].get("invalid", "filter") is None
                   for layer in item["spec"].get("layer", [item["spec"]]))
        self.check(screen, f"{name}: empty values", "drawn at $0" if kept else "gap", "gap", "chart rule")
        ok = drawn == golden and all(low <= value <= high for value in golden if value is not None)
        self.check(screen, f"{name}: drawn values", f"{len(drawn)} match" if ok else drawn, f"{len(golden)} match")


def integers_in(value):
    if isinstance(value, int):
        yield abs(value)
    elif isinstance(value, (dict, list)):
        for item in (value.values() if isinstance(value, dict) else value):
            yield from integers_in(item)


ANY_MONEY = re.compile(r"\$[\d,.]*\d")
GOOD_MONEY = re.compile(r"\$\d{1,3}(?:,\d{3})*\.\d{2}")


def sweep(screen, month, others=None, extra=()):
    """Safety net: every amount in any text or table must be a golden amount and well formatted."""
    allowed = {0, GUESS, *extra, *integers_in(month)}
    for values in (others or {}).values():              # charts over time also show the other months
        allowed |= {values["net_spending"], abs(values["surplus"]), abs(values.get("change", 0))}
    found = []
    for item in screen.items:
        texts = [item.get("text") or "", *(c for row in item.get("rows", []) for c in row)]
        found += [amount for text in texts for amount in ANY_MONEY.findall(text)]
    bad = sorted({a for a in found if not GOOD_MONEY.fullmatch(a) or int(re.sub(r"[$,.]", "", a)) not in allowed})
    screen.check("Every amount on the page", "unknown or badly formatted amounts", ", ".join(bad) or "none", "none")


# --- Streamlit -------------------------------------------------------------------------------

def home_overview(screen, m, rows):
    card, label = "Financial overview", month_name(screen.month)
    screen.metric(card, "Spending", f"{money(m['net_spending'])} spent")
    screen.metric(card, "Purchases", m["counts"]["expense"])
    screen.metric(card, "Refunds", m["counts"]["refund"])
    screen.metric(card, "Net recorded cash flow", money(m["surplus"]))
    screen.contains(card, "average, gross and refunds", f"Average purchase: {money(m['average_purchase'])} · Gross purchases "
                    f"{money(m['gross_expenses'])}, refunds {money(m['refunds'])}", "Average purchase")
    left_out = [(k, m["counts"][k]) for k in ("income", "transfer", "unknown") if m["counts"][k]]
    screen.contains(card, "items left out", f"{sum(n for _, n in left_out)} items excluded from spending ("
                    + ", ".join(f"{n} {k}" for k, n in left_out) + ")", "excluded from spending")
    dates = f"{day(m['first_day'])} - {day(m['last_day'])}, 2026"
    screen.contains(card, "activity dates", f"Data: {dates}", "Data:")
    for field, column, limit in (("merchants", "Merchant", 10), ("categories", "Category", None)):
        want = [(name, money(v["net"]), v["purchases"], v["refunds"], "n/a" if v["average"] is None else money(v["average"]))
                for name, v in list(m[field].items())[:limit]]
        screen.table(card, f"spending by {column.lower()}", want, first_column=column)

    xray = "Financial X-Ray"
    spending = [r for r in rows if r["type"] in ("expense", "refund")]
    others = [r for r in rows if r["type"] not in ("expense", "refund")]
    screen.contains(card, "headline", f"Spending, {label} — {money(m['net_spending'])}", "**Spending,", xray)
    # Both X-Ray tables start with a Date column; only the full rows tell them apart.
    corrected = screen.step[0] in "456" and build_golden.CORRECTION["transaction_id"]
    screen.table(card, "included rows", [(r["date"], r["name"], r["category"] + (" (changed by you)" if r["id"] == corrected else ""),
                                          money(-r["cents"])) for r in spending],
                 lambda r: r[:4], "Date", xray)
    screen.table(card, "excluded rows", [(r["date"], r["name"], money(r["cents"])) for r in others], lambda r: r[:3], "Date", xray)
    screen.contains(card, "check line", f"Included rows add up to {money(m['net_spending'])}", "add up", xray)
    screen.contains(card, "coverage dates", f"Coverage: {dates}", "Coverage:", xray)


def home_trends(screen, m, months):
    part = "Spending trends"
    monthly, running = screen.find(part, "chart")
    shown = months_back(screen.month, 4)                # a month without data is None: a gap, never $0
    layers = monthly["spec"]["layer"]
    points = layers[-1]["data"]["values"]
    screen.chart(part, "monthly chart", monthly, [p["total_cents"] for p in points], [months[p]["net_spending"] if p in months else None for p in shown])
    solid = [p["month"] for p in layers[0]["data"]["values"] if p["solid_cents"] is not None]
    dashed = any(isinstance(layer["mark"], dict) and layer["mark"].get("strokeDash") for layer in layers)
    screen.check(part, "monthly chart: months not known to be complete", "dashed" if dashed and not solid else "solid", "dashed", "chart rule")
    want = []
    for earlier, p in zip([None, *shown], shown):
        if earlier in months:
            change = f"{money(months[p]['change'])} ({percent(months[p]['change_tenths_pct'])})"
        else:
            change = f"no baseline ({month_name(earlier).split()[0] + ' missing' if earlier else 'no earlier month in the chart'})"
        want.append((month_name(p), money(months[p]["net_spending"]) if p in months else "no data", change))
    screen.table(part, "monthly table with changes", want, lambda r: (r[0], r[1], r[3]), "Month")
    screen.chart(part, "running total chart", running, [p["cents"] for p in running["data"]], list(m["running"].values()))
    screen.table(part, "running total table", [(day(d), money(c)) for d, c in m["running"].items()], lambda r: r[:2], "Day")
    screen.contains(part, "month total sentence", f"spending came to {money(m['net_spending'])}", "came to")


def home(screen, m, months, rows):
    home_overview(screen, m, rows)
    fewer, part = m["fewer_purchases"], "What If? fewer purchases"
    screen.metric(part, "You'd save", money(fewer["saving"]))
    screen.contains(part, "average used", f"average {fewer['merchant']} purchase of {money(fewer['average'])}", "average")
    home_trends(screen, m, months)
    part = "Monthly snapshot"
    for label, key in (("Verified income", "income"), ("Net expenses", "net_spending"), ("Verified surplus", "surplus")):
        screen.metric(part, label, money(m[key]))
    screen.contains(part, "net expenses formula", f"{money(m['gross_expenses'])} expenses - {money(m['refunds'])} refunds = "
                    f"{money(m['net_spending'])}", "refunds =")
    screen.contains(part, "unresolved value", f"Unresolved value: {money(m['unknown_absolute'])} absolute", "Unresolved value")
    screen.table("Selected month's transactions", "all rows",
                 [(r["date"], r["name"], money(r["cents"]), r["type"], r["category"]) for r in rows],
                 lambda r: (r[0], r[1], r[3], r[4], r[5]))
    for name, key in (("income", "income"), ("net expenses", "net_spending"), ("surplus", "surplus")):
        screen.metric("What If?", f"Scenario baseline {name}", money(m[key]))
    # CSV import records no coverage (open bug OPEN-01), so these parts must hold back, not show a number.
    for part, words in (("Guess the Damage", "isn't offered"), ("Wrapped cards", "isn't fully imported"), ("Money Awards", "no awards")):
        text = " ".join(i.get("text", "") for i in screen.items if i["section"] == part)
        held = words in text and not ANY_MONEY.search(text)
        screen.check(part, "held back, coverage not recorded", "not shown" if held else text or None, "not shown", "missing coverage rule")


def wrapped(screen, m):
    name = "Wrapped"
    for label, key in (("income", "income"), ("net expenses", "net_spending"), ("surplus", "surplus")):
        screen.metric("Wrapped: Reveal", f"Classified {label}", money(m[key]), name)
    chart = screen.find("Wrapped: Reveal", "chart")[0]
    screen.chart(name, "estimate chart", chart, [r["cents"] for r in chart["data"]], [GUESS, m["net_spending"]])
    screen.table("Wrapped: Reveal", "estimate table", [("Your guess", money(GUESS)), ("Actual", money(m["net_spending"]))], first_column="Value", screen=name)
    screen.table("Wrapped: Income sources", "income sources", [(k, money(v)) for k, v in m["income_sources"].items()],
                 first_column="Source description", screen=name)
    award = m["most_active_category"]
    screen.contains("Wrapped: Category award", "category award", f"{award['name']} · {award['rows']} classified", "classified", name)
    screen.metric("Wrapped: Largest expense", "Largest classified expense outflow", money(m["largest"][0]["cents"]), name)
    screen.table("Wrapped: Daily heatmap", "daily totals", [(d, money(c)) for d, c in m["daily"].items()], lambda r: r[:2], "Activity date", name)
    left_out = m["counts"]["transfer"] + m["counts"]["unknown"]
    screen.contains("Wrapped: Coverage and narration", "row counts", f"{m['rows']} imported rows in this month; {left_out} excluded", "imported rows", name)


def ask(screen, m):
    answers = {"What was my income in June 2026?": m["income"], "What were my expenses in June 2026?": m["net_spending"],
               "How much did I spend on Groceries in June 2026?": m["categories"]["Groceries"]["net"],
               "Show my top 5 expenses in June 2026": m["largest_five"], LARGEST: m["largest"][0]["cents"],
               "What was my surplus in June 2026?": m["surplus"]}
    for question, cents in answers.items():
        screen.metric(f"Ask: {question}", "Ask Compass result", money(cents), "Ask Compass", question)
        for chart in screen.find(f"Ask: {question}", "chart"):
            screen.chart("Ask Compass", f"chart for \"{question}\"", chart, [r["cents"] for r in chart["data"]], [0, cents])


def streamlit(rows, items, before, after, statement):
    def screen(step, month=FLOW):
        return Screen(rows, items, "Streamlit", step, month)

    top_five = [m["largest_five"] for m in before.values()]
    for month, m in before.items():
        page = screen("1 load demo", month)
        home(page, m, before, statement(page))
        sweep(page, m, before)
    page = screen("4 after correction")
    home(page, after[FLOW], after, statement(page))
    ask(page, after[FLOW])
    sweep(page, after[FLOW], after, top_five)
    page = screen("3 evidence")
    ask(page, before[FLOW])
    sweep(page, before[FLOW])
    for step, months in (("2 Wrapped", before), ("5 Wrapped again", after)):
        page = screen(step)
        wrapped(page, months[FLOW])
        sweep(page, months[FLOW])

    page, rent = screen("6 What If?"), after[FLOW]["rent"]
    part = "What If?"
    screen_text = f"Rent delta = {money(rent['new'])} - {money(rent['existing'])} = {money(rent['delta'])}"
    page.contains(part, "rent delta", screen_text, "Rent delta")
    page.metric(part, "Projected monthly surplus", money(rent["projected"]))
    page.contains(part, "difference from baseline", f"({money(after[FLOW]['surplus'])}) = {money(-rent['delta'])}.", "Difference from baseline")
    page.metric(part, "Six-month static extrapolation", money(rent["six_months"]))
    sweep(page, after[FLOW])


# --- public demo -----------------------------------------------------------------------------

def bars(screen, values, missing="none"):
    """Bar lengths were measured on the page: every bar needs the same px per dollar, counted from $0."""
    part, columns = "Surplus bars", screen.find("The bigger picture", "bars")[0]["columns"]
    drawn = [c for c in columns if "month" in c]
    shown, want = [(c["month"], same_minus(c["text"])) for c in drawn], [(m, money(v)) for m, v in values.items()]
    screen.check(part, "amounts", f"{len(shown)} match" if shown == want else shown, f"{len(want)} match")
    if shown == want:
        tallest = max(drawn, key=lambda c: abs(values[c["month"]]))
        scale = (tallest["above"] - tallest["below"]) / values[tallest["month"]]
        wrong = [c["label"] for c in drawn if scale <= 0 or abs(c["above"] - c["below"] - values[c["month"]] * scale) > 1]
        screen.check(part, "length and direction from $0", ", ".join(wrong) or "correct", "correct", "chart rule, measured on the page")
    gaps = "; ".join(f"{c['text']}, {c['label']}" for c in columns if "month" not in c)
    screen.check(part, "missing months", gaps or "none", missing, "chart rule")


def demo_overview(screen, m, months):
    for label, key in (("Verified income", "income"), ("Net expenses", "net_spending"), ("Verified surplus", "surplus")):
        screen.metric("Overview", label, money(m[key]))
    part = "Where it went"
    screen.metric(part, "Net spending", money(m["net_spending"]))
    ranked = [(name, v["net"]) for name, v in m["categories"].items()]
    listed = ranked[:5] + [("Other", sum(v for _, v in ranked[5:]))]
    screen.table(part, "category list", [(name, money(v)) for name, v in listed])
    stops, total, expected = screen.find(part, "donut")[0]["stops"], sum(v for _, v in listed), [0]
    for _, value in listed:
        expected.append(expected[-1] + value * 100 / total)
    right = len(stops) == len(listed) and all(abs(start - expected[i]) < .01 and abs(end - expected[i + 1]) < .01
                                              for i, (start, end) in enumerate(stops))
    screen.check(part, "ring segments", "correct" if right else stops, "correct", "each category's share")
    bars(screen, {name: v["surplus"] for name, v in months.items()})
    if m["counts"]["unknown"]:
        screen.contains("Overview", "unresolved rows", f"{m['counts']['unknown']} unresolved transaction(s), {money(m['unknown_absolute'])} excluded", "unresolved")
    screen.contains("Overview", "transfers left out", f"{m['counts']['transfer']} transfer(s) between your accounts, "
                    f"{money(m['transfers_absolute'])} in absolute value", "transfer(s)")
    screen.contains("Overview", "activity dates", f"Activity dates {m['first_day']}–{m['last_day']}", "Activity dates")


def demo_evidence(screen, m, rows):
    name = "Source rows"
    for key, kinds in {"income": ("income",), "expenses": ("expense", "refund"), "surplus": ("income", "expense", "refund")}.items():
        screen.contains(f"Sources: {key}", f"{key} formula", f"{money(m['income'])} income - {money(m['net_spending'])} net expenses = "
                        f"{money(m['surplus'])}", "income", name)
        want = [(r["name"], ("+" if r["cents"] > 0 else "") + money(r["cents"])) for r in rows if r["type"] in kinds]
        screen.table(f"Sources: {key}", f"{key} rows", want, lambda r: (r[1], r[3]), screen=name)
    for question, cents in {"How much did I earn?": m["income"], "What were my expenses?": m["net_spending"],
                            "How much did I spend on groceries?": m["categories"]["Groceries"]["net"],
                            "What were my five largest expenses?": m["largest_five"], "What was my surplus?": m["surplus"]}.items():
        answer = screen.find(f"Ask: {question}", "text")
        screen.check("Ask Compass", question, answer[0]["text"] if answer else None, money(cents))


def demo_wrapped(screen, m, rows):
    name, card = "Wrapped", "Wrapped card {}".format
    for label, key in (("Classified income", "income"), ("Net expenses", "net_spending"), ("Classified surplus", "surplus")):
        screen.contains(card(2), label, f"{label} {money(m[key])}", label, name)
    gap = m["net_spending"] - GUESS
    screen.contains(card(2), "estimate result", f"{'Under' if gap > 0 else 'Over'} by {money(abs(gap))}.", "Your estimate", name)
    for source, cents in m["income_sources"].items():
        screen.contains(card(3), f"income from {source}", f"{source}{money(cents)}", source, name)
    for label, key in (("Expense outflows", "gross_expenses"), ("Refunds", "refunds"), ("Net expenses", "net_spending")):
        screen.contains(card(4), f"card 4: {label}", f"{label} {money(m[key])}", label, name)
    screen.contains(card(4), "award row count", f"{m['most_active_category']['rows']} classified expense/refund rows", "classified expense/refund", name)
    largest = m["largest"][0]
    screen.contains(card(5), "largest expense", f"{largest['name']} · {money(largest['cents'])}", "$", name)
    counts = {d: sum(r["date"] == d and r["type"] in ("expense", "refund") for r in rows) for d in m["daily"]}
    screen.table(card(6), "daily table", [(d, counts[d], money(c)) for d, c in m["daily"].items()], first_column="Activity date", screen=name)
    days = [f"{FLOW}-{n:02}" for n in range(1, 31)]
    want = [f"{d} · " + (money(m["daily"][d]) if d in m["daily"] else "No classified expense or refund rows") for d in days]
    cells = [i["text"] for i in screen.find(card(6), "text") if re.match(r"\d{4}-\d\d-\d\d · ", i["text"])]
    screen.check(name, "heatmap days", "30 days match" if cells == want else next((c for c in cells if c not in want), f"{len(cells)} days"), "30 days match")
    screen.contains(card(7), "row count", f"{m['rows']} imported transaction rows", "imported", name)


def demo(rows, items, before, after, statement):
    def screen(step, month=FLOW):
        return Screen(rows, items, "Public demo", step, month)

    def other(m):           # the "Other" line of the category list
        return [sum(v["net"] for v in list(m["categories"].values())[5:])]

    for month, m in before.items():
        page = screen("1 load demo", month)
        demo_overview(page, m, before)
        sweep(page, m, before, other(m))
    page = screen("4 after correction")
    demo_overview(page, after[FLOW], after)
    demo_evidence(page, after[FLOW], statement(page))
    sweep(page, after[FLOW], after, other(after[FLOW]))
    page = screen("3 evidence")
    demo_evidence(page, before[FLOW], statement(page))
    sweep(page, before[FLOW])
    for step, months in (("2 Wrapped", before), ("5 Wrapped again", after)):
        page, m = screen(step), months[FLOW]
        demo_wrapped(page, m, statement(page))
        sweep(page, m, extra=[abs(m["net_spending"] - GUESS)])

    page, rent, part = screen("6 What If?"), after[FLOW]["rent"], "What If?"
    amounts = [i["text"] for i in page.find(part, "text") if i["text"].startswith("$")]
    page.check(part, "projected surplus", amounts[0] if amounts else None, money(rent["projected"]))
    page.check(part, "six months", amounts[1] if len(amounts) > 1 else None, money(rent["six_months"]))
    page.contains(part, "change from baseline", f"{money(-rent['delta'])} change from your historical baseline", "change from")
    page.contains(part, "rent delta", f"Rent delta (subtract){money(rent['delta'])}", "Rent delta")
    sweep(page, after[FLOW])

    bars(screen("surplus bar test file"), {"2026-01": 100000, "2026-02": -50000, "2026-03": 0, "2026-06": 25000}, "No data, 2 mo.")
    page = screen("phone width")
    for item in page.items:
        problem = ", ".join(item["cut"]) or ("labels overlap" if item["bar_labels_overlap"] else "none")
        page.check(f"{item['section']} at 390 px", "amounts cut off or overlapping", problem if item["amounts"] else None, "none", "measured on the page")


# --- dashboard -------------------------------------------------------------------------------

def wilson(passed, total, z=1.959963984540054):
    """95% Wilson score interval, written out here so it does not come from run_robustness.py."""
    share = passed / total
    middle = share + z * z / (2 * total)
    spread = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    low, high = ((middle + sign * spread) / (1 + z * z / total) * 100 for sign in (-1, 1))
    return f"{low:.1f}–{high:.1f}%"


def dashboard(rows, items):
    """Counted from the cases and months inside the results files, not copied from their summaries."""
    page = Screen(rows, items, "Dashboard", "dashboard", None)
    benchmark, ablation, robust, checks, bug_list = (read(DATA / f"{name}.json") for name in (
        "benchmark_results", "ablation_results", "robustness_results", "release_checks", "finance_bugs"))
    lines = [i["text"] for i in page.find("scorecards", "text")]

    def line(golden, near):
        return golden if any(golden in text for text in lines) else next((text for text in lines if near in text), None)

    def right(cases):
        return sum(case["actual"] == case["expected"] for case in cases)

    cases, counted = benchmark["cases"], "counted from the cases"
    page.check("Scores", "finance accuracy", lines[0], f"{right(cases)}/{len(cases)}", counted)
    interval = wilson(right(cases), len(cases))
    page.check("Scores", "finance accuracy interval", line(interval, "confidence interval"), interval, "Wilson formula")
    grounding = checks["grounding"]
    page.check("Scores", "unverified numbers shown", lines[2], grounding["unsupported_claims_shown"], "release_checks.json")
    text = f"across {grounding['answers_checked']} recorded test answers; {grounding['unsupported_claims_blocked']} unsupported claims blocked"
    page.check("Scores", "answers checked and claims blocked", line(text, "recorded test"), text, "release_checks.json")
    bugs = sum(bug["status"] == "open" and bug["severity"] in ("P0", "P1") for bug in bug_list["bugs"])
    page.check("Scores", "open P0/P1 finance bugs", lines[lines.index("Open P0/P1 finance bugs") + 1], bugs, "counted in finance_bugs.json")

    groups = {}
    for case in cases:
        groups.setdefault(case["category"], []).append(case)
    table = page.find("categories", "table")[0]["rows"]
    page.check("Accuracy by category", "number of categories", len(table), len(groups), counted)
    for shown, group in zip(table, groups.values()):
        page.check("Accuracy by category", shown[0], f"{shown[1]}, {shown[3]}", f"{right(group)}/{len(group)}, {wilson(right(group), len(group))}",
                   "counted from the cases + Wilson formula")

    parts = (("question router", "routing"), ("answer state", "grounding"))
    for (name, key), shown, sentence in zip(parts, page.find("errors", "table"), page.find("errors", "text")):
        labels, cells = robust[key]["labels"], robust[key]["matrix"]
        matrix = [[cells[r][c] for c in labels] for r in labels]
        page.check("Error tables", f"{name} cells", "match" if [[int(c) for c in r[1:]] for r in shown["rows"]] == matrix else "differ",
                   "match", "robustness_results.json")
        page.check("Error tables", f"{name} score", re.search(r"\d+ of \d+", sentence["text"])[0],
                   f"{sum(matrix[i][i] for i in range(len(labels)))} of {sum(map(sum, matrix))}", "added up from the cells")

    months = ablation["by_month"]
    for shown, (name, config) in zip(page.find("ablation", "table")[0]["rows"], ablation["configs"].items()):
        runs = [month["configs"][name] for month in months]
        averages = [f"{sum(Decimal(run[metric]) for run in runs) / len(runs):.2f}" for metric in ("duplicate_pairs", "weak_cards", "cards_shown")]
        different = sum(set(month["configs"][name]["cards"]) != set(month["configs"]["A_full"]["cards"]) for month in months)
        page.check("Ranking test", config["label"], " / ".join(shown[1:]), " / ".join([*averages, f"{different} of {len(months)}"]), "averaged from its months")
    details = [i["text"] for i in page.find("runs", "text")]
    for number, source in enumerate((benchmark, ablation, checks, robust)):
        page.check("Run details", f"commit {number + 1}", details[number * 4], source["meta"]["git_commit"], "its results file")


# --- report ----------------------------------------------------------------------------------

def compare(golden=None, shown=None, browser=None):
    """Every audit row. The arguments let the tests pass in altered copies of the saved files."""
    golden = golden or read(AUDIT / "golden_demo.json")
    shown = shown or read(AUDIT / "displayed_streamlit.json")["items"]
    browser = browser or read(AUDIT / "displayed_browser.json")["items"]
    before, after = golden["before_correction"], golden["before_correction"] | golden["after_correction"]
    original, corrected = build_golden.read_rows(), build_golden.read_rows(golden["correction"])

    def statement(page):
        return [r for r in (corrected if page.step[0] in "456" else original) if r["date"].startswith(page.month)]

    rows = []
    streamlit(rows, shown, before, after, statement)
    demo(rows, browser, before, after, statement)
    dashboard(rows, browser)
    return rows


def is_open(row):
    return any(row.screen == screen and row.element.startswith(element) for screen, element in OPEN)


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


NOT_BY_HAND = "<!-- Written by scripts/audit/run_audit.py. Edit the script, not this file. -->"


def report(rows, code):
    matched, known = sum(r.ok for r in rows), [r for r in rows if not r.ok and is_open(r)]
    lines = ["# Final numerical audit (CMP-1128-D2-03)", "", NOT_BY_HAND, "",
             f"**{matched} of {len(rows)} checks match.** Known and still open: {len(known)}. Unexpected: {len(rows) - matched - len(known)}.", "",
             f"- Audited code: {code}",
             "- Screens: the Streamlit app (`app.py`), the public demo (`docs/index.html`) and the dashboard (`docs/benchmark.html`).",
             "- Flow: load demo, Wrapped, evidence, correct a transaction, Wrapped again, What If?. Steps 2 to 6 use June 2026, "
             "the only demo month with an unresolved row to correct.",
             "- The correction: ATM CASH WITHDRAWAL, June 27, $80.00, from unknown to expense / Cash.",
             "- Golden values: `golden_demo.json`, added up from the two demo statements and the hand-written labels in "
             "`fixtures/synthetic_ground_truth.csv`. No Compass code is used. The sum behind each merchant and category is in its `working` field.",
             "- \"N rows\" means every row of that table was compared, not only the count. \"Every amount on the page\" looks for amounts "
             "that match no golden value.", "",
             "## Still open", ""]
    for (screen, element), why in OPEN.items():
        found = [r for r in known if r.screen == screen and r.element.startswith(element)]
        if found:
            lines.append(f"- {screen}, \"{element}\": {why} Shown: {found[0].shown}. Golden: {found[0].golden}.")
    lines += ["- Awards, Guess the Damage and the Wrapped cards on the Streamlit Home page hold back for every demo month, because CSV import "
              "records no coverage (OPEN-01). They show no number, so there is nothing to compare yet. Audit them when that bug is closed.", "",
              "## Sign-off", "", "| Role | Name | Date | Commit checked | Result |", "|---|---|---|---|---|",
              "| Dev 2 (audit) | | | | |", "| Dev 1 (independent recheck, `dev1_recheck.md`) | | | | |", "",
              "## All checks", ""]
    for app in ("Streamlit", "Public demo", "Dashboard"):
        lines += [f"### {app}", "", "| # | Step | Screen | Element | Shown | Golden | Source | Match |", "|---:|---|---|---|---|---|---|---|"]
        lines += [f"| {n} | {r.step} | {cell(r.screen.split(': ', 1)[1])} | {cell(r.element)} | {cell(r.shown)} | {cell(r.golden)} | {r.source} | "
                  f"{'Yes' if r.ok else 'No (open)' if is_open(r) else '**No**'} |"
                  for n, r in enumerate(rows, 1) if r.screen.startswith(app)]
        lines.append("")
    return "\n".join(lines)


def recheck(rows):
    lines = ["# Independent recheck for Dev 1 (CMP-1128-D2-03)", "", NOT_BY_HAND, "",
             "Work out your own values before you open `final_audit.md`, `golden_demo.json` or the two `displayed_*.json` files. "
             "Those hold Dev 2's values and results.", "",
             "1. Golden sources: `fixtures/synthetic_checking_2026_Jan-Jun.csv`, `fixtures/synthetic_savings_2026_Jan-Jun.csv` and the labels in "
             "`fixtures/synthetic_ground_truth.csv`. For the dashboard, use the cases and months inside `docs/data/*.json`, not their summaries.",
             "2. Rules: net spending = expenses - refunds. Surplus = income - net spending. Transfers and unknown rows are left out. "
             "The average purchase ignores refunds and rounds half up.",
             "3. Use June 2026 for steps 2 to 6. In Wrapped, enter $2,000.00 as the estimate. In step 4, change ATM CASH WITHDRAWAL (June 27, $80.00) "
             "to expense / Cash. In What If?, replace the rent with $1,475.00.",
             "4. Charts: $0 is on the axis, labels are dollars, missing months are gaps, incomplete months are marked.", "",
             "| # | Step | Screen | Element | Your golden value | Shown on screen | Match |", "|---:|---|---|---|---|---|---|"]
    lines += [f"| {n} | {r.step} | {cell(r.screen)} | {cell(r.element)} | | | |" for n, r in enumerate(rows, 1)]
    return "\n".join([*lines, "", "Name, date and commit checked:", ""])


def code_state():
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()

    changed = git("status", "--porcelain", "--", "app.py", "compass", "OmApp", "docs", "scripts/audit", "fixtures", ":!docs/audit")
    return f"commit `{git('rev-parse', 'HEAD')}`" + (" with uncommitted changes. Run this again after committing." if changed else "")


def main():
    parser = argparse.ArgumentParser(description="Compare every displayed number with its golden value.")
    parser.add_argument("--collect", action="store_true", help="record the screens again first (about a minute)")
    if parser.parse_args().collect:
        here = Path(__file__).parent
        for command in ([sys.executable, here / "build_golden.py"], [sys.executable, here / "collect_displayed.py"],
                        ["node", here / "collect_browser.mjs"]):
            subprocess.run([str(part) for part in command], cwd=ROOT, check=True)
    rows = compare()
    for name, text in (("final_audit.md", report(rows, code_state())), ("dev1_recheck.md", recheck(rows))):
        (AUDIT / name).write_text(text, encoding="utf-8", newline="\n")
    unexpected = [r for r in rows if not r.ok and not is_open(r)]
    matched = sum(r.ok for r in rows)
    print(f"{matched}/{len(rows)} match, {len(rows) - matched - len(unexpected)} known open, {len(unexpected)} unexpected")
    for r in unexpected:
        print(f"  {r.step} | {r.screen} | {r.element}: shown {r.shown!r}, golden {r.golden!r}")
    return 1 if unexpected else 0


if __name__ == "__main__":
    raise SystemExit(main())
