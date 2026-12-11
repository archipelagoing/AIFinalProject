"""Write the ticket 16 evidence artifact: artifacts/ticket16_trends.json.

    python scripts/dump_trends_artifact.py

Seeds the synthetic October + September fixtures into an in-memory database, builds the trends
for end month 2026-11 (August-November) and 2026-10, and records: the monthly series, the
month-over-month changes, the slope, the cumulative line, the sentences shown, the chart settings
that matter (zero-based axis, gap for missing, dashed partial) and pass/fail against the Week 2
guide's hand-worked values (pages 35-36). A second database with October only shows the
"not enough full months" case. sort_keys + indent, so reruns produce the same file.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compass import trends  # noqa: E402
from compass.db import connect  # noqa: E402
from compass.seed_synthetic import load_fixture, seed  # noqa: E402

FIXTURES = ROOT / "tests" / "python" / "fixtures"
OUT = ROOT / "artifacts" / "ticket16_trends.json"

GUIDE = {
    "series": [["2026-08", None, "missing"], ["2026-09", 8550, "full"],
               ["2026-10", 3700, "full"], ["2026-11", 600, "partial"]],
    "changes": [["2026-09", None, None], ["2026-10", -4850, "-56.7"], ["2026-11", -3100, "-83.8"]],
    "slope_cents": -4850,
    "october_cumulative": [["2026-10-03", 575], ["2026-10-10", 1200], ["2026-10-15", 5200],
                           ["2026-10-20", 3700]],
    "sentences": [
        "Your spending fell by $48.50 a month (September to October).",
        "November only has data through Nov 4, so it's shown dashed and left out of the trend.",
        "No data for August.",
    ],
}


def git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def chart_flags(series: list[dict], cum: dict) -> dict:
    trend = trends.trend_chart(series).to_dict()["layer"]
    flags = {
        "trend_y_zero": all(l["encoding"]["y"]["scale"]["zero"] is True for l in trend),
        "trend_y_domain": trend[0]["encoding"]["y"]["scale"]["domain"],
        "trend_missing_is_gap": trend[0]["mark"].get("invalid", "default") is None,
        "trend_partial_dashed": any(l["mark"].get("strokeDash") == trends.DASH for l in trend),
        "y_label_expr": trend[0]["encoding"]["y"]["axis"]["labelExpr"],
    }
    if cum["state"] == "ready":
        spec = trends.cumulative_chart(cum).to_dict()
        flags["cumulative_y_zero"] = spec["encoding"]["y"]["scale"]["zero"] is True
        flags["cumulative_y_domain"] = spec["encoding"]["y"]["scale"]["domain"]
        flags["cumulative_interpolate"] = spec["mark"]["interpolate"]
    return flags


def run(con, end_month: str) -> dict:
    data = trends.build_trends(con, end_month, trends.DEFAULT_MONTHS)
    return {
        "end_month": data["end_month"],
        "series": [{k: p[k] for k in ("month", "total_cents", "coverage", "covered_through",
                                      "evidence_ids", "excluded")} for p in data["series"]],
        "changes": data["changes"],
        "slope": data["slope"],
        "warnings": data["warnings"],
        "cumulative": {k: data["cumulative"][k] for k in ("month", "state", "total_cents",
                                                           "points", "excluded")},
        "sentences": data["sentences"],
        "cumulative_sentences": data["cumulative_sentences"],
        "dropped_sentences": data["dropped_sentences"],
        "chart": chart_flags(data["series"], data["cumulative"]),
        "table": trends.trend_table(data),
    }


def checks(nov: dict, octo: dict, oct_only: dict) -> list[dict]:
    def item(name, actual, expected):
        return {"check": name, "expected": expected, "actual": actual, "pass": actual == expected}

    series = [[p["month"], p["total_cents"], p["coverage"]] for p in nov["series"]]
    changes = [[c["month"], c["delta_cents"], c["pct"]] for c in nov["changes"][1:]]
    cum = [[p["date"], p["cents"]] for p in octo["cumulative"]["points"]]
    return [
        item("series Aug-Nov", series, GUIDE["series"]),
        item("changes Sep-Nov", changes, GUIDE["changes"]),
        item("September says no baseline", nov["changes"][1]["note"], "no baseline (August missing)"),
        item("slope (full months only)", nov["slope"]["slope_cents"], GUIDE["slope_cents"]),
        item("October cumulative", cum, GUIDE["october_cumulative"]),
        item("cumulative ends at monthly total", cum[-1][1], octo["cumulative"]["total_cents"]),
        item("sentences", nov["sentences"], GUIDE["sentences"]),
        item("no sentence dropped by claims verifier", nov["dropped_sentences"], []),
        item("y-axis zero-based", nov["chart"]["trend_y_zero"], True),
        item("missing month is a gap", nov["chart"]["trend_missing_is_gap"], True),
        item("partial month dashed", nov["chart"]["trend_partial_dashed"], True),
        item("October only: no baseline", oct_only["slope"]["slope_cents"], None),
        item("October only: sentence", oct_only["sentences"][0],
             "Not enough full months to show a trend yet."),
    ]


def main() -> int:
    con = connect(":memory:")
    seed(con, load_fixture())
    seed(con, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    nov, octo = run(con, "2026-11"), run(con, "2026-10")
    con.close()
    con = connect(":memory:")
    seed(con, load_fixture())
    oct_only = run(con, "2026-11")
    con.close()

    results = checks(nov, octo, oct_only)
    artifact = {
        "ticket": "CMP-1121-D2-02",
        "title": "Spending insights and trend charts",
        "acceptance": "Comparisons handle missing baseline.",
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head": git("rev-parse", "--short", "HEAD"),
        "fixtures": ["tests/python/fixtures/synthetic_oct.json",
                     "tests/python/fixtures/synthetic_sep.json"],
        "end_2026_11": nov,
        "end_2026_10": octo,
        "october_only_end_2026_11": oct_only,
        "checks": results,
        "passed": sum(r["pass"] for r in results),
        "total": len(results),
        "all_pass": all(r["pass"] for r in results),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {artifact['passed']}/{artifact['total']} checks pass")
    return 0 if artifact["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
