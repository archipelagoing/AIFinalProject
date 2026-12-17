"""Ticket 20 - CMP-1126-D2-03: what does each insight-ranking rule do?

  python scripts/ablation/run_ablation.py              writes docs/data/ablation_results.json,
                                                       docs/ablation.md and docs/assets/ablation/*.svg
  --out DIR      write under DIR/docs (default: this repo)

Turns one ranking rule off at a time and ranks the same candidates for the same 21 month pairs.
It measures the ranking in compass/insights.py; it never changes the production rules.
Metrics are stored as text, so every machine writes the same numbers.
"""

import argparse
import importlib.util
import json
import platform
import sys
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from html import escape
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from compass import insights  # noqa: E402

FIRST_MONTH, LAST_MONTH = date(2025, 1, 1), date(2026, 10, 1)
SAME_STORY = Decimal("0.5")   # fixed here, so a changed production rule cannot hide its own effect
WEAK_BELOW = 3

FULL = {"weights": insights.WEIGHTS, "min_evidence": insights.MIN_EVIDENCE, "diversity": True}
CONFIGS = {   # each differs from A in exactly one rule (checked by tests/python/test_ablation.py)
    "A_full": FULL,
    "B_no_diversity": {**FULL, "diversity": False},
    "C_no_evidence_min": {**FULL, "min_evidence": 1},
    "D_size_only": {**FULL, "weights": (Decimal(1), Decimal(0), Decimal(0))},
}
LABELS = {"A_full": "A: full rules", "B_no_diversity": "B: no duplicate removal",
          "C_no_evidence_min": "C: no evidence minimum", "D_size_only": "D: size of change only"}
# metric -> (title, which extreme is the worst month)
METRICS = {
    "duplicate_pairs": ("Duplicate pairs per month", max),
    "same_merchant_repeats": ("Same-merchant repeats per month", max),
    "weak_cards": ("Weak cards per month", max),
    "agreement_with_a": ("Agreement with A (1 = same cards)", min),
    "cards_shown": ("Cards shown per month", min),
}


def load_benchmark():
    """Ticket 18's runner: its database build, data hash and Git state are reused here."""
    spec = importlib.util.spec_from_file_location("benchmark_runner", ROOT / "scripts/benchmark/run_benchmark.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- measuring -------------------------------------------------------------------------------

def month_pairs(first=FIRST_MONTH, last=LAST_MONTH):
    """[(previous month, month), ...] as first days of the month."""
    months, current = [], first
    while current <= last:
        months.append(current)
        current = insights.month_bounds(current)[1]
    return list(zip(months, months[1:]))


def key(card):
    return (card.candidate.kind, card.candidate.entity)


def same_story(a, b):
    return insights.overlap(a.candidate.evidence_ids, b.candidate.evidence_ids) >= SAME_STORY


def measure(cards, baseline):
    """The metrics for one month. `baseline` is config A's cards for the same month."""
    pairs = [(a, b) for a, b in combinations(cards, 2) if same_story(a, b)]
    mine, full = {key(c) for c in cards}, {key(c) for c in baseline}
    either = mine | full
    return {
        "duplicate_pairs": Decimal(len(pairs)),
        # One merchant has one candidate, so "the same merchant on two cards" can never happen.
        # Counted instead: a merchant card beside a category card telling the same story.
        "same_merchant_repeats": Decimal(sum(
            {a.candidate.kind, b.candidate.kind} == {insights.KIND_MERCHANT, insights.KIND_CATEGORY}
            for a, b in pairs)),
        "weak_cards": Decimal(sum(len(c.candidate.evidence_ids) < WEAK_BELOW for c in cards)),
        "agreement_with_a": Decimal(len(mine & full)) / len(either) if either else Decimal(1),
        "cards_shown": Decimal(len(cards)),
    }


def text(value):
    return str(value.quantize(Decimal("0.01"), ROUND_HALF_UP))


def summarise(months):
    """Average and worst month for each metric; `months` is [(month, metrics, same cards, same order)]."""
    out = {}
    for name, (_, worst) in METRICS.items():
        values = [(metrics[name], month) for month, metrics, _, _ in months]
        extreme = worst(v for v, _ in values)
        out[name] = {"average": text(sum(v for v, _ in values) / len(values)), "worst": text(extreme),
                     "worst_month": next(m for v, m in values if v == extreme)}
    out["months_with_different_cards"] = sum(not same_cards for _, _, same_cards, _ in months)
    out["months_reordered_only"] = sum(same_cards and not same_order for _, _, same_cards, same_order in months)
    return out


def run():
    bench = load_benchmark()
    folder = ROOT / bench.BASE_REL
    con = bench.load_db(folder, {})
    collected, by_month, warnings = {name: [] for name in CONFIGS}, [], set()
    for previous, current in month_pairs():
        # Built once per month: every config ranks the same candidates.
        candidates, statuses, month_warnings = insights.build_candidates(
            con, insights.month_bounds(previous), insights.month_bounds(current))
        if "missing" in statuses:
            raise RuntimeError(f"no data for {previous:%Y-%m} or {current:%Y-%m}")
        warnings.update(month_warnings)
        picks = {name: insights.rank(candidates, **config)[0] for name, config in CONFIGS.items()}
        month, baseline = f"{current:%Y-%m}", [key(c) for c in picks["A_full"]]
        entry = {"month": month, "candidates": len(candidates), "configs": {}}
        for name, cards in picks.items():
            metrics, shown = measure(cards, picks["A_full"]), [key(c) for c in cards]
            collected[name].append((month, metrics, set(shown) == set(baseline), shown == baseline))
            entry["configs"][name] = {"cards": [f"{kind}: {entity}" for kind, entity in shown],
                                      **{metric: text(value) for metric, value in metrics.items()}}
        by_month.append(entry)
    con.close()
    commit, dirty = bench.git_state(ROOT)
    return {
        "meta": {"git_commit": commit, "uncommitted_changes": dirty, "data_sha256": bench.data_sha256([folder]),
                 "month_pairs": len(by_month), "warnings": sorted(warnings),
                 "python": platform.python_version(), "os": platform.system(), "machine": platform.machine(),
                 "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "configs": {name: {"label": LABELS[name], "weights": [str(w) for w in config["weights"]],
                           "min_evidence": config["min_evidence"], "diversity": config["diversity"]}
                    for name, config in CONFIGS.items()},
        "summary": {name: summarise(months) for name, months in collected.items()},
        "by_month": by_month,
        "limitations": LIMITATIONS,
    }


LIMITATIONS = [
    "User relevance was not tested: Compass stores no relevance signal (no pins or dismissals), so there is "
    "nothing to switch off.",
    "This data cannot show whether the weights change which cards appear. After duplicates are removed, no month "
    "has more than 5 different stories, and there are 5 card slots, so every story is shown whatever its score.",
    "The data is fictional: 22 monthly statements, 21 month pairs, 4 categories with exactly one merchant each. "
    "Every merchant card therefore repeats its category card, so duplicates are more common than in real spending.",
    "The weights, the minimum of 3 transactions and the 50% overlap limit were set by hand. This compares them "
    "with one alternative each; it does not show they are the best values.",
    "The metrics describe the cards, not whether people find them useful. No users were asked.",
    "CSV import records no coverage, so every month pair carries the warning unverified_period.",
    "Averages have no confidence intervals yet; those are Gate 6 work (CMP-1128-D2-01).",
]


# --- output ----------------------------------------------------------------------------------

INK, MUTED, LINE, GRID = "#191919", "#666666", "#c2c2c2", "#ececec"
SERIES = (("average", "Average month", "#257de0"), ("worst", "Worst month", "#f47230"))


def chart(metric, summary):
    """One grouped bar chart as a plain SVG: no chart library, and the same file on every machine."""
    title = METRICS[metric][0]
    left, top, plot_w, plot_h, bar, gap = 48, 84, 592, 190, 24, 2
    peak = max(Decimal(summary[name][metric][field]) for name in CONFIGS for field, _, _ in SERIES)
    top_value = max(1, int(peak.to_integral_value(rounding="ROUND_CEILING")))
    described = "; ".join(f"{LABELS[n]}: average {summary[n][metric]['average']}, worst {summary[n][metric]['worst']}"
                          for n in CONFIGS)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 664 316" width="664" height="316" role="img" '
           f'aria-label="{escape(title)}. {escape(described)}" font-family="system-ui, Segoe UI, Arial, sans-serif">',
           '<rect width="664" height="316" fill="#ffffff"/>',
           f'<text x="24" y="30" font-size="16" font-weight="600" fill="{INK}">{escape(title)}</text>']
    for i, (_, label, colour) in enumerate(SERIES):
        out.append(f'<rect x="{24 + i * 130}" y="44" width="10" height="10" rx="2" fill="{colour}"/>'
                   f'<text x="{40 + i * 130}" y="53" font-size="12" fill="{MUTED}">{label}</text>')
    for tick in range(top_value + 1):
        y = top + plot_h - plot_h * tick // top_value
        out.append(f'<line x1="{left}" x2="{left + plot_w}" y1="{y}" y2="{y}" stroke="{GRID if tick else LINE}"/>'
                   f'<text x="{left - 8}" y="{y + 4}" font-size="12" fill="{MUTED}" text-anchor="end">{tick}</text>')
    slot = plot_w // len(CONFIGS)
    for i, name in enumerate(CONFIGS):
        centre = left + slot * i + slot // 2
        for j, (field, _, colour) in enumerate(SERIES):
            value = summary[name][metric][field]
            height = int((Decimal(value) / top_value * plot_h).to_integral_value())
            x, base = centre - bar - gap // 2 + j * (bar + gap), top + plot_h
            if height:
                r = min(4, height)
                out.append(f'<path d="M{x} {base}v{r - height}q0 {-r} {r} {-r}h{bar - 2 * r}q{r} 0 {r} {r}'
                           f'v{height - r}z" fill="{colour}"/>')
            out.append(f'<text x="{x + bar // 2 + (-4 if j == 0 else 4)}" y="{base - height - 6}" font-size="11" '
                       f'fill="{INK}" text-anchor="middle">{value}</text>')
        out.append(f'<text x="{centre}" y="{top + plot_h + 20}" font-size="12" fill="{MUTED}" '
                   f'text-anchor="middle">{escape(LABELS[name])}</text>')
    return "\n".join(out + ["</svg>"]) + "\n"


def markdown(report):
    meta, s = report["meta"], report["summary"]
    b, c, d = s["B_no_diversity"], s["C_no_evidence_min"], s["D_size_only"]
    n = meta["month_pairs"]
    short = {"duplicate_pairs": "Duplicate pairs", "same_merchant_repeats": "Same-merchant repeats",
             "weak_cards": "Weak cards", "agreement_with_a": "Agreement with A", "cards_shown": "Cards shown"}
    rows = ["| Config | " + " | ".join(short.values()) + " | Months with different cards | Months reordered only |",
            "|---" * (len(short) + 3) + "|"]
    for name in CONFIGS:
        cells = [f"{s[name][m]['average']} ({s[name][m]['worst']})" for m in short]
        rows.append(f"| {LABELS[name]} | " + " | ".join(cells) +
                    f" | {s[name]['months_with_different_cards']} | {s[name]['months_reordered_only']} |")
    return "\n".join([
        "# Insight ranking ablation (CMP-1126-D2-03)", "",
        "<!-- Written by scripts/ablation/run_ablation.py. Edit the script, not this file. -->", "",
        f"Each test switches off one ranking rule and ranks the same candidates for the same {n} month pairs "
        "(January 2025 to October 2026, fictional data).", "",
        "## Result", "",
        f"- **Duplicate removal matters most.** Without it, an average month shows {b['duplicate_pairs']['average']} "
        f"pairs of cards telling the same story (worst month: {b['duplicate_pairs']['worst']}).",
        f"- **The 3-transaction minimum matters in a few months.** Without it, {c['weak_cards']['average']} weak cards "
        f"appear in an average month (worst month: {c['weak_cards']['worst']}), and the cards change in "
        f"{c['months_with_different_cards']} of {n} months.",
        f"- **The effect of the weights is not settled.** Scoring by size alone changed the order in "
        f"{d['months_reordered_only']} of {n} months and the choice of cards in {d['months_with_different_cards']}. "
        "This data has too few different stories to test the choice of cards (see Limitations).",
        "- The production rules were not changed. Any change is a separate, reviewed decision.", "",
        "## Numbers", "", "Average month, with the worst month in brackets.", "", *rows, "",
        "- **Duplicate pairs:** two cards that share at least 50% of their transactions.",
        "- **Same-merchant repeats:** duplicate pairs made of a merchant card and a category card. The guide's version "
        "(one merchant on two cards) is always 0, because each merchant has only one candidate.",
        "- **Weak cards:** cards backed by fewer than 3 transactions.",
        "- **Agreement with A:** cards in common divided by all cards picked by either (1 = the same cards).",
        "- **Cards shown:** at most 5. For this and for agreement, the worst month is the lowest.", "",
        "## What each rule protects against", "",
        "| Config | Changed from A | The rule protects against |", "|---|---|---|",
        "| A: full rules | nothing: weights 0.5 / 0.3 / 0.2, at least 3 transactions, duplicates removed at 50% overlap | - |",
        "| B: no duplicate removal | duplicate removal off | the same story twice, such as a category and its main merchant |",
        "| C: no evidence minimum | minimum 1 transaction | big swings that come from one or two purchases |",
        "| D: size of change only | weights 1 / 0 / 0 | ignoring large percent changes and how much evidence there is |", "",
        "## Charts", "",
        *[line for m in METRICS for line in (f"![{METRICS[m][0]}](assets/ablation/{m}.svg)", "")],
        "## Limitations", "", *[f"- {item}" for item in report["limitations"]], "",
        "## Reproduce", "", "```sh", "python scripts/ablation/run_ablation.py",
        "python -m pytest -q tests/python/test_ablation.py", "```", "",
        f"- Commit {meta['git_commit']}" + (" plus uncommitted changes" if meta["uncommitted_changes"] else ""),
        f"- Data SHA-256 {meta['data_sha256']}",
        f"- Python {meta['python']}, {meta['os']} {meta['machine']}, {meta['generated_at']}", ""])


def write(report, out):
    docs = Path(out) / "docs"
    files = {docs / "data" / "ablation_results.json": json.dumps(report, indent=2) + "\n",
             docs / "ablation.md": markdown(report),
             **{docs / "assets" / "ablation" / f"{m}.svg": chart(m, report["summary"]) for m in METRICS}}
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    return list(files)


def main():
    parser = argparse.ArgumentParser(description="Insight ranking ablation")
    parser.add_argument("--out", default=ROOT, help="write under this folder's docs/")
    args = parser.parse_args()
    report = run()
    for path in write(report, args.out):
        print("wrote", path)
    for name, values in report["summary"].items():
        print(f"{LABELS[name]:26}", {m: f"{values[m]['average']} ({values[m]['worst']})" for m in METRICS})


if __name__ == "__main__":
    main()
