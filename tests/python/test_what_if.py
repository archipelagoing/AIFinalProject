# tests/python/test_what_if.py
#
# Ticket CMP-1119-D2-03 (Gate 3): What If? tool - golden, edge, reconciliation and determinism tests.
# Acceptance: "Conditional values exact and transparent."
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_what_if.py (NEW file)
#   Tests:     compass/scenarios.py -> what_if and its text helpers (ticket 10 addition)
#   Data:      fixtures/synthetic_oct.json (T1-T7), fixtures/golden_what_if.json (expected values)
#   The rent scenario in the same module keeps its own tests in test_phase4.py.

import json
from pathlib import Path

import pytest

from compass.analytics import LedgerRow, ledger
from compass.db import connect, correct_classification
from compass.scenarios import (
    DISCLAIMER,
    K_MAX,
    K_MIN,
    WEEKS_MAX,
    WEEKS_MIN,
    what_if,
    what_if_amount_text,
    what_if_assumptions,
    what_if_basis_text,
    what_if_label,
    what_if_options,
    what_if_sentence,
)
from compass.seed_synthetic import load_fixture, seed

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOLDEN = json.loads((FIXTURES / "golden_what_if.json").read_text(encoding="utf-8"))
START, END = GOLDEN["period"]["start"], GOLDEN["period"]["end"]
OK_KEYS = {"status", "entity_field", "entity", "k", "weeks", "average_cents", "based_on",
           "gross_cents", "change_cents", "evidence_ids", "assumptions", "disclaimer"}
NO_DATA_KEYS = {"status", "entity_field", "entity", "k", "weeks", "disclaimer"}


@pytest.fixture
def con(tmp_path):
    """Fresh database with T1-T7 (synthetic_oct.json)."""
    c = connect(tmp_path / "compass_what_if.db")
    seed(c, load_fixture())
    yield c
    c.close()


@pytest.fixture
def oct_rows(con):
    return ledger(con, START, END)


def row(id_, cents, kind="expense", merchant="Cafe", category="Coffee", day="2026-10-05"):
    return LedgerRow(id_, day, kind, category, merchant, cents)


# ---------- golden cases (guide table rows 1-4 + edge cases) ----------

@pytest.mark.parametrize("case", GOLDEN["cases"], ids=[c["name"] for c in GOLDEN["cases"]])
def test_golden_case(oct_rows, case):
    result = what_if(oct_rows, **case["input"])
    expected = case["expected"]
    assert result["status"] == expected["status"]
    if expected["status"] == "no_data":
        assert set(result) == NO_DATA_KEYS             # no money fields at all
        return
    assert set(result) == OK_KEYS
    for key in ("average_cents", "based_on", "gross_cents", "change_cents", "evidence_ids"):
        assert result[key] == expected[key], key
    assert what_if_label(result) == expected["label"]
    assert what_if_amount_text(result) == expected["amount_text"]


# ---------- guide table row 5 + other invalid input: rejected, never clamped ----------

@pytest.mark.parametrize("case", GOLDEN["invalid"], ids=[c["name"] for c in GOLDEN["invalid"]])
def test_invalid_input_rejected(oct_rows, case):
    with pytest.raises(ValueError) as error:
        what_if(oct_rows, **case["input"])
    assert str(error.value) == case["error"]


def test_invalid_input_rejected_before_any_math():
    """Rows that would crash the math are never touched when the input is bad."""
    class Boom:
        def __getattr__(self, name):
            raise AssertionError("rows were read before validation")
    with pytest.raises(ValueError):
        what_if([Boom()], entity_field="merchant", entity="Starbucks", k=99, weeks=4)


def test_limits_are_inclusive(oct_rows):
    for k in (K_MIN, K_MAX):
        for weeks in (WEEKS_MIN, WEEKS_MAX):
            result = what_if(oct_rows, entity_field="merchant", entity="Starbucks", k=k, weeks=weeks)
            assert result["change_cents"] == k * 600 * weeks


def test_guide_table_has_all_five_rows():
    names = [c["name"] for c in GOLDEN["cases"] + GOLDEN["invalid"]]
    assert sum(n.startswith("guide_") for n in names) == 6      # rows 1-4, and row 5 covers 2.5 and 99


# ---------- the math ----------

def test_change_is_k_times_average_times_weeks_over_a_grid(oct_rows):
    for k in range(K_MIN, K_MAX + 1, 7):
        for weeks in (1, 2, 4, 13, 52):
            r = what_if(oct_rows, entity_field="merchant", entity="Starbucks", k=k, weeks=weeks)
            assert r["change_cents"] == k * r["average_cents"] * weeks
            assert type(r["change_cents"]) is int and type(r["average_cents"]) is int


def test_average_rounds_half_up_not_bankers():
    rows = [row("A", -500), row("B", -501)]                     # 500.5 -> 501 (banker's would give 500)
    r = what_if(rows, entity_field="merchant", entity="Cafe", k=1, weeks=1)
    assert r["average_cents"] == 501 and r["change_cents"] == 501


def test_average_rounds_down_below_half():
    rows = [row("A", -333), row("B", -333), row("C", -334)]     # 1000 / 3 = 333.33 -> 333
    r = what_if(rows, entity_field="merchant", entity="Cafe", k=3, weeks=2)
    assert r["average_cents"] == 333 and r["change_cents"] == 1998


def test_rounding_happens_once_not_after_multiplying():
    rows = [row("A", -500), row("B", -501)]
    r = what_if(rows, entity_field="merchant", entity="Cafe", k=3, weeks=4)
    assert r["change_cents"] == 3 * 501 * 4                      # 6012, not 3 * 500.5 * 4 = 6006


def test_refunds_only_merchant_is_no_data():
    rows = [row("R", 1500, kind="refund", merchant="Amazon", category="Shopping")]
    assert what_if(rows, entity_field="merchant", entity="Amazon", k=1, weeks=1)["status"] == "no_data"


def test_unknown_rows_are_not_purchases():
    rows = [row("U", -900, kind="unknown")]
    assert what_if(rows, entity_field="merchant", entity="Cafe", k=1, weeks=1)["status"] == "no_data"


def test_empty_month_is_no_data():
    assert what_if([], entity_field="category", entity="Coffee", k=2, weeks=4)["status"] == "no_data"


def test_entity_match_is_exact():
    rows = [row("A", -600, merchant="Starbucks")]
    assert what_if(rows, entity_field="merchant", entity="starbucks", k=1, weeks=1)["status"] == "no_data"


# ---------- transparency: evidence reconciles, assumptions and disclaimer always present ----------

def test_evidence_rows_reconcile_to_the_average(oct_rows):
    by_id = {r.id: r for r in oct_rows}
    for field, entity in [("merchant", "Starbucks"), ("merchant", "Amazon"), ("category", "Coffee")]:
        r = what_if(oct_rows, entity_field=field, entity=entity, k=2, weeks=4)
        rows = [by_id[i] for i in r["evidence_ids"]]
        assert all(x.kind == "expense" and getattr(x, field) == entity for x in rows)
        assert -sum(x.amount_cents for x in rows) == r["gross_cents"]
        assert len(rows) == r["based_on"]
        assert abs(r["gross_cents"] - r["average_cents"] * r["based_on"]) * 2 <= r["based_on"]


def test_evidence_ids_are_in_date_order_whatever_the_input_order(oct_rows):
    r = what_if(list(reversed(oct_rows)), entity_field="merchant", entity="Starbucks", k=2, weeks=4)
    assert r["evidence_ids"] == ["T1", "T2"]


def test_disclaimer_on_every_result(oct_rows):
    for entity in ("Starbucks", "Trader Joe's"):
        assert what_if(oct_rows, entity_field="merchant", entity=entity, k=2, weeks=4)["disclaimer"] == DISCLAIMER
    assert "not a forecast" in DISCLAIMER


def test_assumptions_text():
    assert what_if_assumptions(600, 2, 4) == [
        "Each purchase costs your average of $6.00",
        "2 fewer purchases every week for 4 weeks",
        "Refunds are not counted in the average",
    ]
    assert what_if_assumptions(600, -1, 1)[1] == "1 more purchase every week for 1 week"
    assert what_if_assumptions(600, 1, 2)[1] == "1 fewer purchase every week for 2 weeks"


def test_basis_and_sentence_text(oct_rows):
    r = what_if(oct_rows, entity_field="merchant", entity="Starbucks", k=2, weeks=4)
    assert what_if_basis_text(r) == "Based on your average Starbucks purchase of $6.00 across 2 purchases."
    assert what_if_sentence(r) == ("If each purchase costs $6.00, 2 fewer purchases every week "
                                   "for 4 weeks would save $48.00.")
    more = what_if(oct_rows, entity_field="merchant", entity="Starbucks", k=-1, weeks=2)
    assert what_if_sentence(more) == ("If each purchase costs $6.00, 1 more purchase every week "
                                      "for 2 weeks would cost an extra $12.00.")
    one = what_if(oct_rows, entity_field="merchant", entity="Amazon", k=1, weeks=1)
    assert what_if_basis_text(one).endswith("across 1 purchase.")


def test_no_hedging_words_in_any_text(oct_rows):
    r = what_if(oct_rows, entity_field="merchant", entity="Starbucks", k=2, weeks=4)
    text = " ".join([what_if_basis_text(r), what_if_sentence(r), *r["assumptions"]]).lower()
    for word in ("about", "approximately", "roughly", "~", "will save"):
        assert word not in text


def test_readme_example_three_fewer_at_13_dollars():
    """README: average $13.00, three fewer similar purchases = $39.00 (weeks = 1)."""
    rows = [row(f"TB{i:02d}", -1300, merchant="Taco Bell", category="Fast food") for i in range(11)]
    r = what_if(rows, entity_field="merchant", entity="Taco Bell", k=3, weeks=1)
    assert r["average_cents"] == 1300 and r["change_cents"] == 3900 and r["based_on"] == 11


# ---------- options for the widget ----------

def test_options_list_only_merchants_with_purchases(oct_rows):
    assert what_if_options(oct_rows, "merchant") == ["Amazon", "Starbucks"]
    assert what_if_options(oct_rows, "category") == ["Coffee", "Shopping"]
    with pytest.raises(ValueError):
        what_if_options(oct_rows, "description")


# ---------- corrections flow through; source data never changes ----------

def test_user_correction_changes_the_average(con):
    correct_classification(con, "T2", "transfer", "Transfer")      # user says T2 wasn't a purchase
    r = what_if(ledger(con, START, END), entity_field="merchant", entity="Starbucks", k=2, weeks=4)
    assert r["average_cents"] == 575 and r["based_on"] == 1 and r["evidence_ids"] == ["T1"]
    assert r["change_cents"] == 4600


def test_what_if_never_writes(con):
    before = con.execute("SELECT * FROM transactions ORDER BY id").fetchall()
    changes = con.total_changes
    what_if(ledger(con, START, END), entity_field="merchant", entity="Starbucks", k=2, weeks=4)
    assert con.total_changes == changes
    assert con.execute("SELECT * FROM transactions ORDER BY id").fetchall() == before


# ---------- determinism ----------

def test_same_input_same_json_every_time(oct_rows):
    runs = [json.dumps(what_if(oct_rows, entity_field="category", entity="Coffee", k=2, weeks=4),
                       sort_keys=True) for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]
    json.loads(runs[0])                                               # JSON-safe for Dev 3 / Dev 4
