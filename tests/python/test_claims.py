# tests/python/test_claims.py
#
# Ticket 14 - CMP-1121-D2-03: Financial conversation regression (Gate 4 exit).
# Acceptance: "Unsupported numeric claims blocked."
#
# What this file proves:
#   1. Every recorded case in fixtures/conversation_cases.json gives the hand-worked result
#      (pass / blocked, which claims, what is displayed).
#   2. The recorded tool outputs are REAL: re-running the tools reproduces
#      fixtures/conversation_outputs.json exactly.
#   3. extract_claims / allowed_values / verify follow the ticket's rules (exact match, abs
#      values, traced-only, excluded never allowed, unit-aware counts, fail closed).
#   4. The verifier sits on the answer path: questions.display_text() is used by app.py, and
#      an AppTest proves an unverified answer never reaches the screen.
#
# HOW THIS FILE RELATES TO THE REPO
#   NEW: git_repo/tests/python/test_claims.py
#   Uses: compass/claims.py (new), compass/questions.py (display_text, answer_tool_output),
#         scripts/record_conversation_outputs.py (new), app.py (Ask Compass hook).

import ast
import json
import logging
import sys
from decimal import Decimal
from pathlib import Path

import pytest

from compass import claims, questions
from compass.claims import (
    NO_EVIDENCE_TEXT, allowed_values, extract_claims, fallback_text, verify, verify_and_log,
)

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "python" / "fixtures"
sys.path.insert(0, str(ROOT / "scripts"))
import record_conversation_outputs as recorder  # noqa: E402


def _no_floats(text):
    raise AssertionError(f"float in conversation fixture: {text}")


CASES_DOC = json.loads((FIXTURES / "conversation_cases.json").read_text(encoding="utf-8"),
                       parse_float=_no_floats)
OUTPUTS_DOC = json.loads((FIXTURES / "conversation_outputs.json").read_text(encoding="utf-8"),
                         parse_float=_no_floats)
CASES = CASES_DOC["cases"]
RECORDED = OUTPUTS_DOC["outputs"]
STARBUCKS = RECORDED["starbucks_oct"]


def outputs_for(case):
    """Names -> recorded real outputs; dicts are hand-made synthetic outputs."""
    return [RECORDED[o] if isinstance(o, str) else o for o in case["outputs"]]


# ---------------------------------------------------------------------------
# 1. The regression cases
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", CASES, ids=[f"{c['id']:03d}_{c['name']}" for c in CASES])
def test_conversation_case(case):
    outputs = outputs_for(case)
    result = verify(case["answer"], outputs)
    actual = {
        "ok": result.ok,
        "unsupported": [c.text for c in result.unsupported],
        "display": ("answer" if result.display_text == case["answer"] and result.ok
                    else "no_evidence" if result.display_text == NO_EVIDENCE_TEXT
                    else "fallback"),
    }
    expected = {"ok": case["expected_ok"], "unsupported": case["expected_unsupported"],
                "display": case["expected_display"]}
    assert actual == expected, (
        f"case {case['id']} {case['name']}\n  answer:   {case['answer']!r}\n"
        f"  expected: {expected}\n  actual:   {actual}\n  why:      {case['why']}")
    if not result.ok:
        # A blocked answer's text must never be what is displayed.
        assert result.display_text != case["answer"]
        if case["expected_display"] == "fallback":
            assert result.display_text == fallback_text(outputs)


def test_guide_fallback_text_for_case_3():
    """Week 2 guide: what the user sees when "$45" is blocked."""
    result = verify("You spent $45 at Starbucks.", [STARBUCKS])
    assert result.display_text == (
        "I couldn't verify part of that answer, so here's what your data shows: "
        "Starbucks, October 2026: $12.00 across 2 purchases. [Show sources]")


# ---------------------------------------------------------------------------
# 2. Meta tests: the suite can't silently shrink or drift
# ---------------------------------------------------------------------------

def test_all_eleven_guide_cases_present():
    assert sorted(c["id"] for c in CASES if c["id"] <= 11) == list(range(1, 12))


def test_case_ids_unique_and_in_documented_ranges():
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids))
    for c in CASES:
        if c["id"] >= 100:
            assert c["author"] == "dev1", c
        elif c["id"] <= 11:
            assert c["author"] in {"guide", "dev2-draft", "dev1"}, c
        else:
            assert c["author"] in {"dev2", "dev2-draft"}, c


def test_cases_have_all_fields_and_known_outputs():
    fields = {"id", "name", "author", "answer", "outputs", "expected_ok",
              "expected_unsupported", "expected_display", "why"}
    for c in CASES:
        assert fields <= set(c), c["id"]
        assert c["expected_display"] in CASES_DOC["expected_display"]
        assert c["expected_ok"] == (c["expected_display"] == "answer"), c["id"]
        for o in c["outputs"]:
            assert isinstance(o, dict) or o in RECORDED, (c["id"], o)


def test_every_claim_kind_has_a_blocked_and_a_passing_case():
    seen = set()
    for c in CASES:
        result = verify(c["answer"], outputs_for(c))
        for claim in result.claims:
            seen.add((claim.kind, claim in result.unsupported))
    for kind in ("money", "percent", "count"):
        assert (kind, True) in seen and (kind, False) in seen, kind


def test_recorded_outputs_are_what_the_tools_return_today():
    """conversation_outputs.json must equal a fresh recording (no hand-edited numbers)."""
    assert recorder.render(recorder.record()) == \
        (FIXTURES / "conversation_outputs.json").read_text(encoding="utf-8")


def test_recorded_outputs_all_carry_evidence():
    for name, out in RECORDED.items():
        assert out["result_id"].startswith("res_"), name
        assert "evidence_ids" in out, name


# ---------------------------------------------------------------------------
# 3. Rules, unit by unit
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("You spent $12.00.", [("money", "$12.00", 1200)]),
    ("$12", [("money", "$12", 1200)]),
    ("$1,963.00", [("money", "$1,963.00", 196300)]),
    ("-$5.75", [("money", "-$5.75", 575)]),
    ("\u2212$5.75", [("money", "\u2212$5.75", 575)]),
    ("$ 12.00", [("money", "$ 12.00", 1200)]),
    ("$12, then", [("money", "$12,", 1200)]),
    ("12 dollars", [("money", "12 dollars", 1200)]),
    ("12.50 USD", [("money", "12.50 USD", 1250)]),
    ("$1.2k", [("money", "$1.2k", None)]),
    ("$12.5.0", [("money", "$12.5.0", None)]),
    ("118.2%", [("percent", "118.2%", Decimal("118.2"))]),
    ("-56.7%", [("percent", "-56.7%", Decimal("56.7"))]),
    ("118.2 percent", [("percent", "118.2 percent", Decimal("118.2"))]),
    ("2 visits", [("count", "2 visits", 2)]),
    ("three visits", [("count", "three visits", 3)]),
    ("1 refund", [("count", "1 refund", 1)]),
    ("5 transactions", [("count", "5 transactions", 5)]),
    ("visited 3 times", [("count", "3 times", 3)]),
])
def test_extract_claims_finds(text, expected):
    assert [(c.kind, c.text, c.value) for c in extract_claims(text)] == expected


@pytest.mark.parametrize("text", [
    "In 2026 you did well.", "On 2026-10-03.", "STARBUCKS #1234", "#1234 visits",
    "Call 555-1234.", "Version 1.2.3", "at one time", "v2 purchases", "October 4",
    "Here\u2019s what the selected source rows show.", "",
])
def test_extract_claims_ignores(text):
    assert extract_claims(text) == []


def test_extract_claims_keeps_positions_and_order():
    text = "That's 2 visits, averaging $6.00."
    found = extract_claims(text)
    assert [c.text for c in found] == ["2 visits", "$6.00"]
    assert all(text[c.start:c.end] == c.text for c in found)


def test_extract_claims_rejects_non_text():
    with pytest.raises(TypeError):
        extract_claims(1200)


def test_allowed_values_starbucks():
    allowed = allowed_values([STARBUCKS])
    assert {1200, 600} <= allowed.cents
    assert allowed.counts_for("purchases") == {2}
    assert allowed.counts_for("transactions") == {2}
    assert allowed.counts_for("refunds") == {0}
    assert allowed.pcts == frozenset()


def test_allowed_values_untraced_gives_nothing():
    bare = {k: v for k, v in STARBUCKS.items() if k not in {"result_id", "evidence_ids"}}
    bare["lines"] = [{k: v for k, v in line.items() if k != "evidence_ids"}
                     for line in bare["lines"]]
    allowed = allowed_values([bare])
    assert allowed.cents == frozenset() and allowed.counts_by_key == ()


def test_allowed_values_result_id_alone_is_traced():
    assert allowed_values([{"result_id": "res_0123456789ab", "included_sum_cents": -3700}]).cents == {3700}


def test_allowed_values_skips_excluded_and_bools_and_floats():
    out = {"result_id": "res_0123456789ab", "spending_cents": 100, "complete_cents": True,
           "pct_change": 1.5, "excluded": [{"amount_cents": -50000, "count": 9}]}
    allowed = allowed_values([out])
    assert allowed.cents == {100}           # True is not 1 cent; excluded skipped
    assert allowed.pcts == frozenset()      # a float percentage is not exact -> refused
    assert allowed.counts_by_key == ()


def test_allowed_values_missing_period_adds_nothing():
    allowed = allowed_values([RECORDED["all_aug_vs_sep"]])
    assert allowed.pcts == frozenset()
    assert None not in allowed.cents


def test_allowed_values_compare_and_shares():
    assert Decimal("118.2") in allowed_values([RECORDED["coffee_sep_vs_oct"]]).pcts
    wrapped_like = {"result_id": "res_0123456789ab",
                    "category_shares": {"Coffee": "32.4", "Shopping": "67.6", "Gifts": None}}
    assert allowed_values([wrapped_like]).pcts == {Decimal("32.4"), Decimal("67.6")}


def test_allowed_values_never_adds_values_together():
    allowed = allowed_values([RECORDED["starbucks_oct"], RECORDED["amazon_oct"]])
    assert 3700 not in allowed.cents


@pytest.mark.parametrize("bad", ["not a list", b"bytes", 42, None])
def test_allowed_values_rejects_non_lists(bad):
    with pytest.raises(ValueError):
        allowed_values(bad)


@pytest.mark.parametrize("answer", [None, 12, "", "   "])
def test_verify_fails_closed_on_bad_answers(answer):
    result = verify(answer, [STARBUCKS])
    assert not result.ok and result.used_fallback


def test_verify_fails_closed_on_bad_outputs():
    result = verify("You spent $12.00.", "not a list")
    assert not result.ok and result.display_text == NO_EVIDENCE_TEXT
    deep = node = {}
    for _ in range(60):
        node["x"] = {}
        node = node["x"]
    assert not verify("You spent $12.00.", [deep]).ok


@pytest.mark.parametrize("name", sorted(RECORDED))
def test_fallback_text_itself_passes_the_verifier(name):
    out = RECORDED[name]
    text = fallback_text([out])
    assert verify(text, [out]).ok, text


def test_fallback_without_traced_outputs_has_no_numbers():
    assert fallback_text([]) == NO_EVIDENCE_TEXT
    assert extract_claims(NO_EVIDENCE_TEXT) == []


def test_verification_to_dict_is_json_safe():
    data = verify("Coffee rose 118%.", [RECORDED["coffee_sep_vs_oct"]]).to_dict()
    assert json.loads(json.dumps(data))["unsupported"] == ["118%"]


def test_blocked_log_has_claim_text_and_turn_id_only(caplog):
    caplog.set_level(logging.WARNING, logger="compass.claims")
    verify_and_log("You spent $45 at Starbucks.", [STARBUCKS], "res_2f435fa3565a")
    text = caplog.text
    assert "$45" in text and "res_2f435fa3565a" in text
    for private in ("Starbucks", "STARBUCKS", "T1", "1200", "$12.00"):
        assert private not in text, private


def test_passing_answer_is_not_logged(caplog):
    caplog.set_level(logging.WARNING, logger="compass.claims")
    verify_and_log("You spent $12.00 at Starbucks.", [STARBUCKS], "t")
    assert caplog.text == ""


def test_claims_module_has_no_network_or_model_imports():
    tree = ast.parse((ROOT / "compass" / "claims.py").read_text(encoding="utf-8"))
    names = {alias.name.split(".")[0] for node in ast.walk(tree)
             if isinstance(node, (ast.Import, ast.ImportFrom))
             for alias in getattr(node, "names", [])}
    modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not names & {"urllib", "http", "socket", "requests"}
    assert "compass.ollama" not in modules


# ---------------------------------------------------------------------------
# 4. The answer path: questions.py and app.py
# ---------------------------------------------------------------------------

def test_answer_tool_output_and_sentence_verify(app_transactions):
    request = questions.parse_question("income in May 2026", app_transactions, "2026-05")
    answer = questions.execute(app_transactions, request)
    out = questions.answer_tool_output(answer)
    assert out["amount_cents"] == answer.amount_cents
    assert out["evidence_ids"] == [row.id for row in answer.included_rows]
    assert out["period"] == {"start": "2026-05-01", "end": "2026-06-01"}
    sentence = questions.answer_sentence(answer)
    assert sentence.startswith("Income for May 2026: $3,700.00 across ")
    result = questions.display_text(sentence, [out], "get_income:2026-05")
    assert result.ok and result.display_text == sentence


def test_display_text_blocks_and_falls_back(app_transactions):
    request = questions.parse_question("income in May 2026", app_transactions, "2026-05")
    answer = questions.execute(app_transactions, request)
    out = questions.answer_tool_output(answer)
    result = questions.display_text("Your income was $4,500.00.", [out], "get_income:2026-05")
    assert not result.ok
    assert "$4,500.00" not in result.display_text
    assert "Income, May 2026: $3,700.00" in result.display_text


@pytest.fixture
def app_transactions(tmp_path, monkeypatch):
    """Load the app's checking demo through the app itself (same path users take)."""
    from streamlit.testing.v1 import AppTest
    from compass import db
    path = tmp_path / "claims.db"
    monkeypatch.setenv("COMPASS_DB_PATH", str(path))
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    app.button(key="load_checking").click().run(timeout=30)
    con = db.connect(path)
    try:
        return tuple(db.list_transactions(con))
    finally:
        con.close()


def _ask(app, question):
    app.text_input(key="ask_input").input(question)
    next(item for item in app.button if item.label == "Ask Compass").click().run(timeout=30)


def _all_text(app):
    parts = []
    for kind in ("markdown", "caption", "warning", "info", "error", "success"):
        parts += [str(item.value) for item in getattr(app, kind)]
    parts += [str(item.value) for item in app.metric]
    return "\n".join(parts)


def test_app_never_renders_a_blocked_answer(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("COMPASS_DB_PATH", str(tmp_path / "blocked.db"))
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    app.button(key="load_checking").click().run(timeout=30)
    _ask(app, "income in May 2026")
    # A recorded bad model answer for this turn (where Dev 4's narration will write).
    app.session_state["assistant_answer_text"] = "Your income in May 2026 was $4,500.00 over 9 transactions."
    app.run(timeout=30)
    assert not app.exception
    shown = _all_text(app)
    assert "$4,500.00" not in shown and "9 transactions" not in shown
    assert any("couldn't verify part of that answer" in w.value for w in app.warning)
    assert any("Income, May 2026: $3,700.00" in w.value for w in app.warning)
    assert app.session_state["blocked_claim_count"] == 1
    # The deterministic tool result itself is still shown.
    assert {m.label: m.value for m in app.metric}["Ask Compass result"] == "$3,700.00"


def test_app_shows_a_verified_answer_unchanged(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("COMPASS_DB_PATH", str(tmp_path / "ok.db"))
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    app.button(key="load_checking").click().run(timeout=30)
    _ask(app, "income in May 2026")
    assert not app.exception
    # Default path: tone copy + deterministic sentence, verified and shown as a caption.
    assert any("Here\u2019s what the selected source rows show. Income for May 2026: $3,700.00 across"
               in c.value for c in app.caption)
    app.session_state["assistant_answer_text"] = "Your income in May 2026 was $3,700.00."
    app.run(timeout=30)
    assert any(c.value == "Your income in May 2026 was $3,700.00." for c in app.caption)
    assert not any("couldn't verify" in w.value for w in app.warning)


def test_new_question_clears_previous_model_text(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("COMPASS_DB_PATH", str(tmp_path / "clear.db"))
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    app.button(key="load_checking").click().run(timeout=30)
    _ask(app, "income in May 2026")
    app.session_state["assistant_answer_text"] = "Your income in May 2026 was $3,700.00."
    app.run(timeout=30)
    _ask(app, "expenses in May 2026")
    assert "assistant_answer_text" not in app.session_state
    assert not any("couldn't verify" in w.value for w in app.warning)


def test_app_routes_all_ask_compass_prose_through_grounding():
    """Static guard: show_questions() uses grounding.ground_answer (ticket 17, which runs the
    claim verifier) and never prints the tone
    copy or a model answer directly."""
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "show_questions")
    source = ast.get_source_segment((ROOT / "app.py").read_text(encoding="utf-8"), fn)
    assert "grounding.ground_answer(" in source
    assert "grounded.text" in source
    for call in ast.walk(fn):
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) \
                and isinstance(call.func.value, ast.Name) and call.func.value.id == "st":
            for arg in call.args:
                names = {n.id for n in ast.walk(arg) if isinstance(n, ast.Name)}
                assert not names & {"tone_copy", "model_text", "answer_text"}, ast.unparse(call)
