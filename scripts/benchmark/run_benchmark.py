"""Ticket 18 - CMP-1126-D2-01: run the 100 finance cases against the real compass/ functions.

  python scripts/benchmark/run_benchmark.py            writes docs/data/benchmark_results.json
                                                       and docs/benchmark_results.md
  --repo PATH    test another checkout's compass/ and statements (default: this file's repo)
  --out DIR      write under DIR/docs (default: this file's repo)
  --strict       exit 1 if any case fails (default: exit 0 once the run completes)

Tests the deterministic tools only; no language model is involved. Comparison is exact, with no
tolerance. Each failure is marked with a cause:
  import_rule   the importer left a row as "unknown"; the math on the remaining rows is right
  unexplained   anything else: treat it as a possible math bug
"""

import argparse
import hashlib
import json
import platform
import sqlite3
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES_PATH = HERE / "cases.json"
BASE_REL = Path("scripts/synthetic_data_dev2/synthetic_bank_statements_dev2")
EXTRA_DIR = HERE.parent / "synthetic_data_dev2" / "benchmark_extra"


# --- fingerprints ----------------------------------------------------------------------------

def text_bytes(path):
    """File bytes with Windows line endings removed, so every OS gets the same hash."""
    return path.read_bytes().replace(b"\r\n", b"\n")


def data_sha256(folders):
    digest = hashlib.sha256()
    for folder in folders:
        for path in sorted(folder.glob("*.csv")):
            digest.update(path.name.encode() + b"\0" + text_bytes(path) + b"\0")
    return digest.hexdigest()


def git_state(repo):
    """(commit, uncommitted changes to the tested code or data?), or (None, None) outside Git."""
    def git(*command):
        return subprocess.run(["git", *command], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
    try:
        return git("rev-parse", "HEAD"), bool(git("status", "--porcelain", "--", "compass", "scripts"))
    except (OSError, subprocess.CalledProcessError):
        return None, None


# --- databases -------------------------------------------------------------------------------

def load_db(folder, coverage, aliases=None):
    """A fresh in-memory database, filled through the app's own CSV importer."""
    from compass import db
    from compass.importer import import_statement

    con = db.connect(":memory:")
    for path in sorted(folder.glob("*.csv")):
        result = import_statement(con, path.read_bytes(), path.name, source_namespace="benchmark")
        if not result.ok or result.imported_rows != result.total_rows:
            raise RuntimeError(f"{path.name} did not import cleanly: {result.issues}")
        # Labelled setup: CSV import records no coverage, so the benchmark adds it.
        if path.name in coverage:
            con.execute("INSERT INTO import_coverage(import_id, covered_start, covered_end) VALUES(?,?,?)",
                        (result.import_id, *coverage[path.name]))
    for pattern, merchant in (aliases or {}).items():
        db.set_merchant_alias(con, pattern, merchant)
    con.commit()
    return con


def open_databases(repo, setup):
    return {("base", False): load_db(repo / BASE_REL, {}),
            ("base", True): load_db(repo / BASE_REL, setup["base_coverage"]),
            ("extra", False): load_db(EXTRA_DIR, setup["extra_coverage"], setup["extra_aliases"])}


def private_copy(con, corrections):
    """Corrections change data, so each of those cases gets its own copy."""
    from compass import db

    copy = sqlite3.connect(":memory:")
    con.backup(copy)
    copy.row_factory = con.row_factory
    for step in corrections:
        for source_id in step["ids"]:
            found = copy.execute("SELECT id FROM transactions WHERE source_transaction_id = ?", (source_id,)).fetchall()
            if len(found) != 1:
                raise RuntimeError(f"correction needs exactly one row for {source_id}, found {len(found)}")
            if step["kind"] == "restore":
                db.restore_classification(copy, found[0][0])
            else:
                db.correct_classification(copy, found[0][0], step["kind"], step["category"])
    return copy


# --- one adapter per tool: real result -> plain dict -----------------------------------------

def reasons(excluded):
    return dict(sorted(Counter(e["reason"] for e in excluded).items()))


def _summary(tool):
    def call(con, **args):
        from compass import tools
        out = getattr(tools, tool)(con, **args).model_dump(mode="json")
        lines = [[line["key"], line["spending_cents"]] for line in out["lines"]]
        return {**out, "top_line": lines[0] if lines else None, "excluded": reasons(out["excluded"])}
    return call


def _net_cash_flow(con, **args):
    from compass import tools
    out = tools.net_cash_flow(con, **args).model_dump(mode="json")
    return {**out, "excluded": reasons(out["excluded"])}


def _get_transactions(con, **args):
    from compass import tools
    out = tools.get_transactions(con, **args).model_dump(mode="json")
    return {"count": len(out["rows"]), "net_cents": out["net_cents"],
            "types": dict(sorted(Counter(r["type"] for r in out["rows"]).items()))}


def _compare_periods(con, a, b, **args):
    from compass import tools
    out = tools.compare_periods(con, *a, *b, **args).model_dump(mode="json")
    return {"a_status": out["a"]["status"], "a_total_cents": out["a"]["total_cents"],
            "b_status": out["b"]["status"], "b_total_cents": out["b"]["total_cents"],
            "delta_cents": out["delta_cents"], "pct_change": out["pct_change"], "warnings": out["warnings"]}


def _category_trend(con, **args):
    from compass import tools
    out = tools.category_trend(con, **args).model_dump(mode="json")
    series = out["series"]
    return {"months": [p["month"] for p in series], "statuses": [p["status"] for p in series],
            "totals": [p["total_cents"] for p in series], "warnings": out["warnings"]}


def _what_if(con, month, **args):
    from compass.analytics import ledger
    from compass.scenarios import what_if
    year, number = map(int, month.split("-"))
    end = f"{year + number // 12:04d}-{number % 12 + 1:02d}-01"
    return what_if(ledger(con, f"{month}-01", end), **args)


def _guess(con, month, guess, category=None):
    from compass.scenarios import guess_target, play_guess
    target = guess_target(con, month, category)
    if target["status"] != "ok":
        return target
    played = play_guess(target, guess)
    return {"status": "ok", **played, "rel_error_pct": str(played["rel_error_pct"])}


TOOLS = {"merchant_summary": _summary("merchant_summary"), "category_summary": _summary("category_summary"),
         "net_cash_flow": _net_cash_flow, "get_transactions": _get_transactions,
         "compare_periods": _compare_periods, "category_trend": _category_trend,
         "what_if": _what_if, "guess": _guess}


# --- scoring ---------------------------------------------------------------------------------

def same(actual, expected):
    """Exact equality, types included: 1 is not True and 100 is not 100.0."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(same(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(map(same, actual, expected))
    return actual == expected


def run_case(case, databases):
    from compass.tool_contracts import ToolError

    con = databases[case["data"], case.get("coverage") == "full_months"]
    copy = private_copy(con, case["corrections"]) if "corrections" in case else None
    expected = case["expected"]
    try:
        full = TOOLS[case["tool"]](copy or con, **case["args"])
        actual = {k: full.get(k, "<no such field>") for k in expected}
    except ToolError as error:
        actual = {"error": error.envelope["error"]}
    except Exception as error:  # one broken case must not stop the other 99
        actual = {"error": type(error).__name__}
    finally:
        if copy is not None:
            copy.close()
    passed = same(actual, expected)
    row = {"id": case["id"], "category": case["category"], "tool": case["tool"], "note": case["note"],
           "pass": passed, "expected": expected, "actual": actual}
    if not passed:
        current = case.get("expected_current_rule")
        row["cause"] = "import_rule" if current is not None and same(actual, current) else "unexplained"
    return row


def run(repo=ROOT):
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    suite = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    databases = open_databases(repo, suite["setup"])
    try:
        rows = [run_case(case, databases) for case in suite["cases"]]
    finally:
        for con in databases.values():
            con.close()

    by_category = {}
    for row in rows:
        entry = by_category.setdefault(row["category"], {"passed": 0, "total": 0})
        entry["total"] += 1
        entry["passed"] += row["pass"]
    causes = Counter(row["cause"] for row in rows if not row["pass"])
    commit, dirty = git_state(repo)
    passed = sum(row["pass"] for row in rows)
    return {
        "ticket": "CMP-1126-D2-01 Finance 100-case benchmark",
        "data": "Fictional statements only. Deterministic tools only; no language model.",
        "meta": {"git_commit": commit, "uncommitted_changes": dirty,
                 "data_sha256": data_sha256([repo / BASE_REL, EXTRA_DIR]),
                 "cases_sha256": hashlib.sha256(text_bytes(CASES_PATH)).hexdigest(),
                 "python": platform.python_version(), "os": platform.system(), "machine": platform.machine(),
                 "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "setup_notes": ["Import coverage is added by the benchmark; CSV import does not record it yet.",
                        "Merchant aliases for ShopRite and Amazon are added to the extra data set."],
        "summary": {"total": len(rows), "passed": passed, "failed": len(rows) - passed,
                    "failed_import_rule": causes["import_rule"], "failed_unexplained": causes["unexplained"]},
        "by_category": by_category,
        "cases": rows,
    }


# --- output ----------------------------------------------------------------------------------

def markdown(report):
    def show(value):
        return "`" + json.dumps(value, ensure_ascii=False) + "`"

    meta, total = report["meta"], report["summary"]
    lines = ["# Finance benchmark", "", "Generated by `scripts/benchmark/run_benchmark.py`. Do not edit by hand.", "",
             f"**{total['passed']} / {total['total']} passed.** Failures: {total['failed_import_rule']} from import rules, "
             f"{total['failed_unexplained']} unexplained.", "",
             f"- Commit `{meta['git_commit']}`" + (" with uncommitted changes" if meta["uncommitted_changes"] else ""),
             f"- Data `{meta['data_sha256']}`", f"- Cases `{meta['cases_sha256']}`",
             f"- Python {meta['python']}, {meta['os']} {meta['machine']}, {meta['generated_at']}",
             *[f"- {note}" for note in report["setup_notes"]], "",
             "| Category | Passed | Total |", "|---|---:|---:|",
             *[f"| {name} | {v['passed']} | {v['total']} |" for name, v in report["by_category"].items()], "",
             "## Failures", "", "| Case | Question | Expected | Got | Cause |", "|---|---|---|---|---|",
             *[f"| {r['id']} | {r['note']} | {show(r['expected'])} | {show(r['actual'])} | {r['cause']} |"
               for r in report["cases"] if not r["pass"]], "",
             "## All cases", "", "| Case | Category | Question | Result |", "|---|---|---|---|",
             *[f"| {r['id']} | {r['category']} | {r['note']} | {'PASS' if r['pass'] else 'FAIL'} |" for r in report["cases"]], ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the finance 100-case benchmark.")
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(argv)
    report = run(args.repo.resolve())

    results = args.out / "docs" / "data" / "benchmark_results.json"
    results.parent.mkdir(parents=True, exist_ok=True)
    results.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (args.out / "docs" / "benchmark_results.md").write_text(markdown(report), encoding="utf-8", newline="\n")

    total = report["summary"]
    print(f"Finance benchmark: {total['passed']} / {total['total']} passed")
    for name, v in report["by_category"].items():
        print(f"  {name:<16} {v['passed']:>3} / {v['total']}")
    for r in report["cases"]:
        if not r["pass"]:
            print(f"  FAIL {r['id']} [{r['cause']}] expected {json.dumps(r['expected'])}, got {json.dumps(r['actual'])}")
    return 1 if args.strict and total["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
