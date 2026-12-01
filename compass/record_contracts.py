# compass/record_contracts.py
#
# Ticket CMP-1114-D2-03 (Gate 2 exit): record REAL contract fixtures from the seeded app.
#
# WHAT IT DOES
#   Seeds a brand-new database with the synthetic T1-T7 fixture (ticket 2), calls every tool
#   (through the model path, handle_tool_call) and every UI builder (overview, X-Ray), and saves
#   the exact JSON they return under tests/contracts/<contract>/<case>.json.
#   Fixtures are never written by hand, so they can't drift from what the code really sends.
#
#     python -m compass.record_contracts             # (re)write tests/contracts/
#     python -m compass.record_contracts --check     # write nothing; exit 1 if anything drifted
#
# WHY THE OUTPUT IS STABLE
#   Same fixture -> same transactions -> same data_version -> same result_ids (ticket 3 rule).
#   JSON is written with a fixed indent and '\n' line ends. A changed fixture in a PR therefore
#   means a changed calculation or shape: review it like code.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/record_contracts.py (NEW file)
#   Uses:      compass/seed_synthetic.py (T1-T7), compass/tools.py, compass/overview.py,
#              compass/xray.py, compass/db.py (correct_classification for the stale case),
#              compass/export_schema.py (CONTRACTS: which folder names are valid)
#   Writes:    git_repo/tests/contracts/<contract>/<case>.json
#   Used by:   tests/python/test_contracts.py, scripts/check_contracts.py

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

from compass import overview, tools, xray
from compass.db import connect, correct_classification
from compass.export_schema import CONTRACTS
from compass.seed_synthetic import load_fixture, seed

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "tests" / "contracts"

OCT = {"start": "2026-10-01", "end": "2026-11-01"}
NOV = {"start": "2026-11-01", "end": "2026-12-01"}
SEP = {"start": "2026-09-01", "end": "2026-10-01"}


def dump(value: Any) -> str:
    """Stable JSON text. Key order is the order the code produced (readable, still deterministic)."""
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _fresh_db(folder: Path, name: str) -> sqlite3.Connection:
    con = connect(folder / f"{name}.db")
    seed(con, load_fixture())
    return con


def _tool(con: sqlite3.Connection, name: str, args: dict | str) -> dict:
    """Call one tool exactly as the model loop does. Returns the JSON-ready result or envelope."""
    return tools.handle_tool_call(con, name, args if isinstance(args, str) else json.dumps(args))


def _targets(con: sqlite3.Connection, month: str) -> dict[str, dict]:
    return {t["key"]: t for t in xray.overview_targets(overview.build_overview(con, month))}


# ---------------------------------------------------------------------------
# The cases. Each returns {(contract, case): json_value}.
# ---------------------------------------------------------------------------

TOOL_CASES: list[tuple[str, str, dict]] = [
    # (tool, case, args)  - args are recorded too, as args.<tool>/<case>.json
    ("get_transactions", "oct_all", {"period": OCT}),
    ("get_transactions", "oct_coffee", {"period": OCT, "category": "Coffee", "limit": 20}),
    ("merchant_summary", "oct", {"period": OCT}),
    ("merchant_summary", "oct_amazon", {"period": OCT, "merchant": "Amazon"}),
    ("category_summary", "oct", {"period": OCT}),
    ("category_summary", "nov_partial", {"period": NOV}),
    ("net_cash_flow", "oct", {"period": OCT}),
    ("net_cash_flow", "nov_partial", {"period": NOV}),
    ("compare_periods", "coffee_oct_vs_nov",
     {"scope": "category", "name": "Coffee", "a": OCT, "b": NOV}),
    ("compare_periods", "all_sep_missing_vs_oct", {"scope": "all", "a": SEP, "b": OCT}),
    ("category_trend", "coffee_3_months", {"category": "Coffee", "end_month": "2026-11-01", "months": 3}),
]

ERROR_CASES: list[tuple[str, str, Any]] = [
    # (case, tool, raw arguments: dict or JSON text) -> error.envelope/<case>.json
    ("unknown_tool", "get_balance", {}),
    ("invalid_reversed_period", "category_summary", {"period": {"start": "2026-11-01", "end": "2026-10-01"}}),
    ("invalid_float_limit", "get_transactions",
     '{"period": {"start": "2026-10-01", "end": "2026-11-01"}, "limit": 5.0}'),
    # raw JSON TEXT, exactly as a model would send it (and no float literal in this file)
    ("invalid_extra_field", "net_cash_flow", {"period": OCT, "currency": "EUR"}),
    ("evidence_not_found", "explain_total", {"result_id": "res_000000000000"}),
]


def _record_tools(con: sqlite3.Connection) -> dict[tuple[str, str], Any]:
    out: dict[tuple[str, str], Any] = {}
    for tool, case, args in TOOL_CASES:
        out[(f"args.{tool}", case)] = args
        out[(f"result.{tool}", case)] = _tool(con, tool, args)

    # explain_total needs a real result_id from an earlier result.
    for case, source in (("oct_spending", ("category_summary", "oct")),
                         ("oct_net_cash_flow", ("net_cash_flow", "oct"))):
        args = {"result_id": out[(f"result.{source[0]}", source[1])]["result_id"]}
        out[("args.explain_total", case)] = args
        out[("result.explain_total", case)] = _tool(con, "explain_total", args)

    for case, tool, raw in ERROR_CASES:
        out[("error.envelope", case)] = _tool(con, tool, raw)
    return out


def _record_ui(con: sqlite3.Connection) -> dict[tuple[str, str], Any]:
    out: dict[tuple[str, str], Any] = {}
    for case, month in (("oct", "2026-10"), ("nov_partial", "2026-11"), ("sep_empty", "2026-09")):
        data = overview.build_overview(con, month)
        out[("ui.overview", case)] = data
        out[("ui.xray_targets", case)] = xray.overview_targets(data)

    oct_targets = _targets(con, "2026-10")
    for case, key in (("oct_spending", "spending"), ("oct_net_cash_flow", "net_cash_flow"),
                      ("oct_merchant_amazon", "merchant:Amazon"), ("oct_category_coffee", "category:Coffee")):
        out[("ui.xray", case)] = xray.build_xray(con, oct_targets[key])

    nov = _targets(con, "2026-11")["spending"]
    out[("ui.xray", "nov_partial_spending")] = xray.build_xray(con, nov)

    compare = tools.compare_periods(con, date(2026, 9, 1), date(2026, 10, 1), date(2026, 10, 1), date(2026, 11, 1))
    missing_side = xray.compare_targets(compare)[0]          # September: no import -> no_data
    out[("ui.xray", "compare_missing_period")] = xray.build_xray(con, missing_side)

    fake = dict(oct_targets["spending"], result_id="res_000000000000")
    out[("ui.xray", "error_evidence_not_found")] = xray.build_xray(con, fake)

    tampered = dict(oct_targets["spending"], headline_cents=9999)  # card shows a number the rows don't add to
    out[("ui.xray", "error_reconciliation")] = xray.build_xray(con, tampered)
    return out


def _record_stale(folder: Path) -> dict[tuple[str, str], Any]:
    """Separate database: a correction made AFTER the amount was shown -> stale panel."""
    con = _fresh_db(folder, "stale")
    try:
        shopping = _targets(con, "2026-10")["category:Shopping"]
        correct_classification(con, "T3", "expense", "Gifts")   # T3 leaves Shopping
        return {("ui.xray", "stale_after_correction"): xray.build_xray(con, shopping)}
    finally:
        con.close()


def record_all() -> dict[str, str]:
    """{relative path: file text} for every fixture, e.g. 'result.net_cash_flow/oct.json'."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        con = _fresh_db(folder, "main")
        try:
            values = _record_tools(con) | _record_ui(con)
        finally:
            con.close()
        values |= _record_stale(folder)

    unknown = sorted({contract for contract, _ in values} - set(CONTRACTS))
    if unknown:
        raise RuntimeError(f"fixtures recorded for contracts that don't exist: {unknown}")
    return {f"{contract}/{case}.json": dump(value) for (contract, case), value in sorted(values.items())}


def diff_dir(out_dir: Path, files: dict[str, str]) -> list[str]:
    problems = []
    existing = ({p.relative_to(out_dir).as_posix() for p in out_dir.glob("*/*.json")}
                if out_dir.is_dir() else set())
    for rel, text in files.items():
        path = out_dir / rel
        if not path.is_file():
            problems.append(f"missing  {rel}")
        elif path.read_text(encoding="utf-8") != text:
            problems.append(f"changed  {rel}")
    problems += [f"extra    {rel}" for rel in sorted(existing - set(files))]
    return problems


def write_dir(out_dir: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = out_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    if out_dir.is_dir():
        for path in out_dir.glob("*/*.json"):
            if path.relative_to(out_dir).as_posix() not in files:
                path.unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record Compass contract fixtures from the seeded app.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output folder (default: tests/contracts/)")
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if fixtures are out of date")
    args = parser.parse_args(argv)

    files = record_all()
    if args.check:
        problems = diff_dir(args.out, files)
        if problems:
            print("Contract fixtures are out of date:\n  " + "\n  ".join(problems))
            print("Fix: python -m compass.record_contracts, review every changed number, commit it.")
            return 1
        print(f"Contract fixtures up to date ({len(files)} files).")
        return 0
    write_dir(args.out, files)
    print(f"Wrote {len(files)} fixtures to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
