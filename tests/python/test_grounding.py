"""Ticket 17 - CMP-1126-D2-02: grounding validator and claims UI.

Acceptance: "Zero unsupported numeric claims in release suite."
"""

import json
import logging
from dataclasses import replace
from pathlib import Path

import pytest

from compass import db, grounding, questions
from compass.claims import verify
from compass.grounding import (
    COPY, EXAMPLES, INSUFFICIENT_EVIDENCE, MISSING_COVERAGE, SOURCE_BACKED, UNSUPPORTED_QUESTION,
    ground, ground_answer, ground_error, month_coverage,
)
from compass.seed_synthetic import load_fixture, seed

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "python" / "fixtures"
CASES = json.loads((FIXTURES / "conversation_cases.json").read_text(encoding="utf-8"))["cases"]
RECORDED = json.loads((FIXTURES / "conversation_outputs.json").read_text(encoding="utf-8"))["outputs"]
STARBUCKS = RECORDED["starbucks_oct"]
FULL = {"status": "full", "label": "October 2026", "note": None}
MISSING = {"status": "missing", "label": "September 2024", "note": None}


def outputs_for(case):
    return [RECORDED[o] if isinstance(o, str) else o for o in case["outputs"]]


def everything_shown(g):
    return " ".join(filter(None, (g.text, g.detail, g.coverage_note, *g.facts, *g.examples)))


# --- release suite -------------------------------------------------------------------------

@pytest.mark.parametrize("case", CASES, ids=[f"{c['id']:03d}_{c['name']}" for c in CASES])
def test_release_suite_case(case):
    g = ground(case["answer"], outputs_for(case), coverage=FULL)
    if not case["expected_ok"]:
        assert g.state == INSUFFICIENT_EVIDENCE
        assert g.text != case["answer"]
        assert g.blocked_count == len(case["expected_unsupported"])
    elif verify(case["answer"], outputs_for(case)).claims:
        assert g.state == SOURCE_BACKED and g.text == case["answer"]
        for located in g.claims:
            assert located.sources
            assert case["answer"][located.claim.start:located.claim.end] == located.claim.text


def test_release_suite_shows_zero_unsupported_claims():
    """The ticket's acceptance number: every state's text is re-verified, not only answers."""
    unsupported = []
    for case in CASES:
        g = ground(case["answer"], outputs_for(case), coverage=FULL)
        for text in (g.text, *g.facts):
            unsupported += [c.text for c in verify(text, outputs_for(case)).unsupported]
    assert unsupported == []


# --- states and order ----------------------------------------------------------------------

def test_source_backed_links_amount_to_its_rows():
    g = ground("You spent $12.00 at Starbucks.", [STARBUCKS], coverage=FULL)
    assert g.state == SOURCE_BACKED
    (located,) = g.claims
    assert located.claim.text == "$12.00"
    assert located.evidence_ids == ("T1", "T2")
    assert located.sources[0].result_id == STARBUCKS["result_id"]


def test_sources_are_the_narrowest_part_of_the_output():
    month = {"result_id": "res_000000000001", "evidence_ids": ["T1", "T2", "T3"],
             "total_spending_cents": 5200,
             "lines": [{"key": "Starbucks", "spending_cents": 1200, "evidence_ids": ["T1", "T2"]},
                       {"key": "Amazon", "spending_cents": 4000, "evidence_ids": ["T3"]}]}
    g = ground("Starbucks $12.00, Amazon $40.00, total $52.00.", [month], coverage=FULL)
    assert [c.evidence_ids for c in g.claims] == [("T1", "T2"), ("T3",), ("T1", "T2", "T3")]


def test_insufficient_evidence_shows_tool_facts_only():
    g = ground("You spent $45 at Starbucks.", [STARBUCKS], coverage=FULL)
    assert g.state == INSUFFICIENT_EVIDENCE
    assert g.text == COPY["insufficient_evidence"]
    assert g.facts == ("Starbucks, October 2026: $12.00 across 2 purchases.",)
    assert "$45" not in everything_shown(g) and "$45" not in repr(g)


def test_unsupported_question_comes_before_missing_coverage():
    g = ground("$0", [], question_supported=False, coverage=MISSING)
    assert g.state == UNSUPPORTED_QUESTION and g.examples == EXAMPLES and len(EXAMPLES) == 3


def test_missing_coverage_comes_before_verification_and_never_says_zero():
    zero = {"result_id": "res_000000000002", "total_spending_cents": 0, "evidence_ids": []}
    assert verify("You spent $0.00.", [zero]).ok      # why the order matters
    g = ground("You spent $0.00.", [zero], coverage=MISSING)
    assert g.state == MISSING_COVERAGE
    assert everything_shown(g) == "There's no data for September 2024."


def test_partial_and_unchecked_coverage_stay_source_backed_with_a_note():
    partial = {"status": "partial", "label": "November 2026", "note": "Data through Nov 4."}
    assert ground("$12.00", [STARBUCKS], coverage=partial).coverage_note == "Data through Nov 4."
    g = ground("$12.00", [STARBUCKS])
    assert g.state == SOURCE_BACKED and g.coverage_note == COPY["unknown_note"]


@pytest.mark.parametrize("answer, outputs, coverage", [
    (None, [STARBUCKS], FULL),
    ("", [STARBUCKS], FULL),
    ("You spent $12.00.", None, FULL),
    ("You spent $12.00.", [STARBUCKS], {"status": "typo", "label": "x", "note": None}),
    ("You spent $12.00.", [STARBUCKS], {}),
    ("Everything looks great!", [], FULL),
])
def test_fails_closed(answer, outputs, coverage):
    g = ground(answer, outputs, coverage=coverage)
    assert g.state == INSUFFICIENT_EVIDENCE
    assert not answer or answer not in everything_shown(g)


def test_internal_error_never_shows_the_answer(monkeypatch):
    def broken(*_):
        raise RuntimeError("secret detail")
    monkeypatch.setattr(grounding, "locate_claims", broken)
    g = ground("You spent $12.00.", [STARBUCKS], coverage=FULL)
    assert g.state == INSUFFICIENT_EVIDENCE
    assert "$12.00" not in everything_shown(g) and "secret" not in everything_shown(g)


def test_blocked_claim_is_logged_without_merchant(caplog):
    with caplog.at_level(logging.WARNING):
        ground("You spent $45 at Starbucks.", [STARBUCKS], coverage=FULL)
    assert "$45" in caplog.text and STARBUCKS["result_id"] in caplog.text
    assert "Starbucks" not in caplog.text


def test_shared_copy_file_matches():
    shared = json.loads((ROOT / "docs" / "grounding-states.json").read_text(encoding="utf-8"))
    assert shared == grounding.shared_copy()
    assert not any("$" in text for text in COPY.values())


# --- coverage from the database ------------------------------------------------------------

@pytest.fixture
def seeded(tmp_path):
    con = db.connect(tmp_path / "grounding.db")
    seed(con, load_fixture())
    yield con
    con.close()


def test_month_coverage_statuses(seeded):
    assert month_coverage(seeded, "2026-10") == FULL
    assert month_coverage(seeded, "2026-11") == {
        "status": "partial", "label": "November 2026", "note": "Data through Nov 4."}
    assert month_coverage(seeded, "2024-09") == MISSING


def test_month_coverage_unknown_without_a_coverage_record(seeded):
    seeded.execute("DELETE FROM import_coverage")
    got = month_coverage(seeded, "2026-10")
    assert got["status"] == "unknown" and got["note"] == COPY["unknown_note"]


# --- the app -------------------------------------------------------------------------------

@pytest.fixture
def app(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("COMPASS_DB_PATH", str(tmp_path / "app.db"))
    at = AppTest.from_file(str(ROOT / "app.py")).run(timeout=60)
    at.button(key="load_checking").click().run(timeout=60)
    return at


@pytest.fixture
def transactions(app, tmp_path):
    con = db.connect(tmp_path / "app.db")
    try:
        return tuple(db.list_transactions(con))
    finally:
        con.close()


def ask(at, question):
    at.text_input(key="ask_input").input(question)
    next(b for b in at.button if b.label == "Ask Compass").click().run(timeout=60)
    assert not at.exception


def result_metrics(at):
    return [m.value for m in at.metric if m.label == "Ask Compass result"]


def test_app_source_backed(app):
    ask(app, "income in May 2026")
    assert result_metrics(app) == ["$3,700.00"]
    assert "Sources for $3,700.00" in [e.label for e in app.expander]
    assert any("add up to $3,700.00" in c.value for c in app.caption)
    assert COPY["unknown_note"] in [c.value for c in app.caption]


def test_app_insufficient_evidence(app):
    ask(app, "income in May 2026")
    app.session_state["assistant_answer_text"] = "Your income was $4,500.00."
    app.run(timeout=60)
    assert any(w.value.startswith(COPY["insufficient_evidence"]) for w in app.warning)
    assert not any("$4,500.00" in str(e.value) for kind in ("caption", "warning", "markdown")
                   for e in getattr(app, kind))
    assert not any(e.label.startswith("Sources for") for e in app.expander)


def test_app_missing_coverage(app):
    ask(app, "What were my expenses in September 2024?")
    assert "There's no data for September 2024." in [i.value for i in app.info]
    assert result_metrics(app) == []


@pytest.mark.parametrize("question", ["Should I buy Tesla stock?",
                                      "Should I buy Tesla stock in September 2024?"])
def test_app_unsupported_question(app, question):
    ask(app, question)
    assert any(w.value.startswith(COPY["unsupported_question"]) for w in app.warning)
    assert any(all(e in i.value for e in EXAMPLES) for i in app.info)
    assert result_metrics(app) == []


def test_every_example_question_is_answerable(app, transactions):
    for example in EXAMPLES:
        request = questions.parse_question(example, transactions, "2026-05")
        answer = questions.execute(transactions, request)
        assert ground_answer(questions.answer_sentence(answer), answer).state == SOURCE_BACKED


def test_sources_add_up_for_every_tool_and_month(transactions):
    months = sorted({t.posted_date[:7] for t in transactions})
    for month in months:
        for tool in ("get_income", "get_expenses", "get_surplus", "get_largest_expenses"):
            answer = questions.execute(transactions, questions.Request(tool, month))
            assert grounding.rows_total_cents(answer) == answer.amount_cents, (tool, month)


def test_answer_whose_rows_do_not_add_up_is_withheld(transactions):
    answer = questions.execute(transactions, questions.Request("get_income", "2026-05"))
    g = ground_answer("Income: $3,700.01.", replace(answer, amount_cents=370001))
    assert g.state == INSUFFICIENT_EVIDENCE and g.facts == ()


def test_unexpected_error_text_is_not_shown():
    g = ground_error(ValueError("db path C:/private"))
    assert g.state == INSUFFICIENT_EVIDENCE and "private" not in everything_shown(g)
