"""Ticket 23 - CMP-1128-D2-03: "All demo values match golden fixtures." """

import ast
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "audit"))
import build_golden  # noqa: E402
import run_audit  # noqa: E402

from compass.charts import dollar_bars, guess_actual_chart  # noqa: E402

GOLDEN = run_audit.read(run_audit.AUDIT / "golden_demo.json")
STREAMLIT = run_audit.read(run_audit.AUDIT / "displayed_streamlit.json")["items"]
BROWSER = run_audit.read(run_audit.AUDIT / "displayed_browser.json")["items"]


def unexpected(**changed):
    return [r for r in run_audit.compare(**changed) if not r.ok and not run_audit.is_open(r)]


# --- golden values are independent -----------------------------------------------------------

def test_golden_values_use_no_compass_code_and_are_up_to_date():
    tree = ast.parse((ROOT / "scripts/audit/build_golden.py").read_text(encoding="utf-8"))
    imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imported <= sys.stdlib_module_names
    assert build_golden.build() == GOLDEN


def test_golden_values_agree_with_the_two_older_hand_worked_files():
    monthly = json.loads((ROOT / "fixtures/expected_monthly_totals.json").read_text(), parse_float=str)
    months = GOLDEN["before_correction"]
    assert monthly.keys() == months.keys()
    for month, old in monthly.items():
        new = months[month]
        assert [build_golden.cents(old[k]) for k in ("income", "expenses_net_of_refunds", "surplus_before_transfers_and_unknown")] \
            == [new["income"], new["net_spending"], new["surplus"]]
    demo = run_audit.read(ROOT / "docs/tests/expected-totals.json")
    for old in [demo, *demo["additional_months"]]:
        new = months[old["month"]]
        assert (old["expenses_cents"], old["refunds_cents"], old["change_cents"]) == (new["gross_expenses"], new["refunds"], new["change"])
        assert old["change_pct"] + "%" == run_audit.percent(new["change_tenths_pct"])


# --- the audit itself ------------------------------------------------------------------------

def test_every_displayed_value_matches_except_the_listed_open_one():
    rows = run_audit.compare()
    assert unexpected() == []
    assert {r.element for r in rows if not r.ok} == {f"{run_audit.LARGEST} (Jun)"}


def test_saved_reports_come_from_the_saved_values():
    rows = run_audit.compare()

    def body(text):
        return [line for line in text.splitlines() if not line.startswith(("- Audited code:", "| Dev "))]

    assert body((run_audit.AUDIT / "final_audit.md").read_text(encoding="utf-8")) == body(run_audit.report(rows, ""))
    assert body((run_audit.AUDIT / "dev1_recheck.md").read_text(encoding="utf-8")) == body(run_audit.recheck(rows))


def item(items, **wanted):
    return next(i for i in items if all(i.get(k) == v for k, v in wanted.items()))


@pytest.mark.parametrize("text", ["$2,213.56 spent", "$2213.55 spent", "$2,213.5 spent", "2,213.55 spent"])
def test_audit_catches_a_wrong_amount_or_format(text):
    changed = copy.deepcopy(STREAMLIT)
    item(changed, step="1 load demo", month="2026-06", kind="metric", label="Spending")["text"] = text
    assert [r.element for r in unexpected(shown=changed)][0] == "Spending (Jun)"


def test_audit_catches_an_amount_no_check_names():
    changed = copy.deepcopy(STREAMLIT)
    changed.append({"step": "3 evidence", "month": "2026-06", "section": "New card", "kind": "caption", "text": "You spent $9,999.99"})
    assert [r.shown for r in unexpected(shown=changed)] == ["$9,999.99"]


def test_audit_catches_a_chart_with_plain_numbers_or_a_cut_axis():
    changed = copy.deepcopy(STREAMLIT)
    axis = item(changed, section="Wrapped: Reveal", kind="chart")["spec"]["encoding"]["y"]
    del axis["axis"]
    axis["scale"]["domain"] = [100000, 221355]
    assert [r.shown for r in unexpected(shown=changed)] == ["100000 to 221355", "plain numbers"]


def test_audit_catches_empty_months_drawn_as_zero():
    changed = copy.deepcopy(STREAMLIT)
    item(changed, month="2026-01", section="Spending trends", kind="chart")["spec"]["layer"][0]["mark"]["invalid"] = None
    assert [r.shown for r in unexpected(shown=changed)] == ["drawn at $0"]


def test_audit_catches_a_shortfall_bar_that_points_up():
    changed = copy.deepcopy(BROWSER)
    bar = item(changed, step="surplus bar test file")["columns"][1]
    bar["above"], bar["below"] = bar["below"], bar["above"]
    assert [r.shown for r in unexpected(browser=changed)] == ["Feb '26"]


# --- the app still shows what was recorded ---------------------------------------------------

def test_streamlit_still_shows_the_recorded_values():
    pytest.importorskip("streamlit")
    import collect_displayed
    assert json.loads(json.dumps(collect_displayed.run())) == STREAMLIT


def test_dollar_bars_label_negative_amounts_correctly_and_include_zero():
    spec = dollar_bars(guess_actual_chart(-1500, 3700), "Comparison").to_dict()
    y = spec["encoding"]["y"]
    assert y["scale"]["domain"] == [-1500, 3700]
    assert "'-$'" in y["axis"]["labelExpr"] and "abs(datum.value)" in y["axis"]["labelExpr"]
    empty = dollar_bars(guess_actual_chart(0, 0), "Comparison").to_dict()
    assert empty["encoding"]["y"]["scale"]["domain"] == [0, 100]
