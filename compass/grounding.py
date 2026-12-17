"""Grounding validator: what the user sees for one answer (CMP-1126-D2-02, ticket 17).

compass/claims.py decides whether every number in an answer is in this turn's tool output.
This module turns that decision into one of four states and ties each number to its rows.

    source_backed          every numeric claim verified -> the answer, with sources
    insufficient_evidence  a claim failed, or grounding itself failed -> facts from tools only
    unsupported_question   Compass has no tool for the question -> example questions
    missing_coverage       nothing is imported for the period -> says so, never "$0"

Order of checks: unsupported question -> missing coverage -> verification -> source_backed.
Coverage comes before verification because a tool's 0 for an empty month would otherwise let
"$0" through.

Known limit: claims.verify() matches values, not meaning. "Your income was $12.00" passes if
$12.00 is in the output as spending.

All user-facing copy lives in COPY. docs/grounding-states.json is the same text for the static
demo, and test_grounding.py fails if the two differ.
"""

from __future__ import annotations

import calendar
import logging
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Iterable

from compass import questions
from compass.claims import (
    FALLBACK_HEADER, NO_EVIDENCE_TEXT, Claim, allowed_values, fallback_text, is_supported,
    turn_id_for, verify_and_log,
)
from compass.periods import month_bounds, period_status

LOG = logging.getLogger("compass.grounding")

SOURCE_BACKED = "source_backed"
INSUFFICIENT_EVIDENCE = "insufficient_evidence"
UNSUPPORTED_QUESTION = "unsupported_question"
MISSING_COVERAGE = "missing_coverage"
STATES = (SOURCE_BACKED, INSUFFICIENT_EVIDENCE, UNSUPPORTED_QUESTION, MISSING_COVERAGE)

COPY = {
    "unsupported_question": "I can't answer that from your data yet.",
    "missing_coverage": "There's no data for {period}.",
    "insufficient_evidence": FALLBACK_HEADER,
    "insufficient_evidence_no_facts": NO_EVIDENCE_TEXT,
    "partial_note": "Data through {last_day}.",
    "partial_late_start_note": "Data from {first_day} through {last_day}.",
    "unknown_note": "Full statement coverage is unverified; this month may be incomplete.",
}

EXAMPLES = questions.EXAMPLES[:3]
# Taken from the parser's own list, so every example shown is one Compass can answer.


@dataclass(frozen=True, slots=True)
class Source:
    """One tool result (or part of one) containing a claim's value."""
    result_id: str | None
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class LocatedClaim:
    """A verified claim, where it sits in the text, and what backs it."""
    claim: Claim
    sources: tuple[Source, ...]

    @property
    def evidence_ids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(i for s in self.sources for i in s.evidence_ids))


@dataclass(frozen=True, slots=True)
class Grounding:
    state: str
    text: str
    facts: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    detail: str | None = None          # parser's hint, e.g. "Please specify the year ..."
    coverage_note: str | None = None
    claims: tuple[LocatedClaim, ...] = ()
    blocked_count: int = 0             # how many, never which: blocked text is only logged


# ---------------------------------------------------------------------------
# Coverage
# ---------------------------------------------------------------------------

def _day(value: date) -> str:
    return f"{calendar.month_abbr[value.month]} {value.day}"


def month_label(month: str) -> str:
    """'2024-09' -> 'September 2024'"""
    year, number = month.split("-")
    return f"{calendar.month_name[int(number)]} {year}"


def month_coverage(con, month: str) -> dict:
    """How much of one month is imported: {"status", "label", "note"}.

        Nov 1-4 imported              -> partial, "Data through Nov 4."
        rows but no coverage record   -> unknown (what the app's CSV importer produces today)
        no rows and no coverage       -> missing
    """
    from compass.evidence import coverage_for
    from compass.tool_contracts import DateRange
    start, end = month_bounds(date.fromisoformat(month + "-01"))
    cov = coverage_for(con, DateRange(start=start, end=end))
    has_rows = con.execute(
        "SELECT 1 FROM transactions WHERE posted_date >= ? AND posted_date < ? LIMIT 1",
        (start.isoformat(), end.isoformat())).fetchone() is not None
    status = period_status(cov.covered_start, cov.complete, has_rows)
    note = None
    if status == "partial":
        last = min(cov.covered_end, end) - timedelta(days=1)      # covered_end is exclusive
        if cov.covered_start > start:
            note = COPY["partial_late_start_note"].format(
                first_day=_day(cov.covered_start), last_day=_day(last))
        else:
            note = COPY["partial_note"].format(last_day=_day(last))
    elif status == "unknown":
        note = COPY["unknown_note"]
    return {"status": status, "label": month_label(month), "note": note}


# ---------------------------------------------------------------------------
# Claims -> sources
# ---------------------------------------------------------------------------

def _plain(output: Any) -> Any:
    dump = getattr(output, "model_dump", None)
    return dump(mode="json") if callable(dump) else output


def _find_sources(claim: Claim, node: Any, result_id: str | None,
                  evidence_ids: tuple[str, ...]) -> list[Source]:
    """The narrowest parts of one tool output that contain the claim's value.

    A merchant's own line wins over the whole summary, so "$12.00" opens Starbucks' rows and
    not every row of the month. A part without its own ids uses the ids of what contains it.
    """
    if isinstance(node, (list, tuple)):
        return [s for item in node for s in _find_sources(claim, item, result_id, evidence_ids)]
    if not isinstance(node, dict):
        return []
    result_id = node.get("result_id") or result_id
    evidence_ids = tuple(node.get("evidence_ids") or ()) or evidence_ids
    if not (result_id or evidence_ids):                  # untraced here; a child may be traced
        return [s for key, value in node.items() if key != "excluded"
                for s in _find_sources(claim, value, None, ())]
    if not is_supported(claim, allowed_values([{"evidence_ids": ["traced"], "part": node}])):
        return []
    inner = [s for key, value in node.items() if key != "excluded"
             for s in _find_sources(claim, value, result_id, evidence_ids)]
    return inner or [Source(result_id, evidence_ids)]


def locate_claims(claims: Iterable[Claim], tool_outputs: Iterable[Any]) -> tuple[LocatedClaim, ...]:
    """Attach sources to verified claims. A claim without any source is an error, not a gap."""
    outputs = [_plain(o) for o in tool_outputs]
    located = []
    for claim in claims:
        sources = tuple(dict.fromkeys(_find_sources(claim, outputs, None, ())))
        if not sources:
            raise ValueError("verified claim has no source")
        located.append(LocatedClaim(claim, sources))
    return tuple(located)


# ---------------------------------------------------------------------------
# The four states
# ---------------------------------------------------------------------------

def facts_from(tool_outputs: Iterable[Any]) -> tuple[str, ...]:
    """One sentence per traced tool output, written from its values and never by the model."""
    facts = []
    for output in tool_outputs:
        text = fallback_text([output])
        if text != NO_EVIDENCE_TEXT:
            facts.append(text.removeprefix(FALLBACK_HEADER).removesuffix("[Show sources]").strip())
    return tuple(facts)


def insufficient(facts: tuple[str, ...] = (), *, coverage_note: str | None = None,
                 blocked_count: int = 0) -> Grounding:
    key = "insufficient_evidence" if facts else "insufficient_evidence_no_facts"
    return Grounding(INSUFFICIENT_EVIDENCE, COPY[key], facts=facts,
                     coverage_note=coverage_note, blocked_count=blocked_count)


def unsupported(detail: str | None = None) -> Grounding:
    return Grounding(UNSUPPORTED_QUESTION, COPY["unsupported_question"], examples=EXAMPLES,
                     detail=detail)


def missing(label: str) -> Grounding:
    return Grounding(MISSING_COVERAGE, COPY["missing_coverage"].format(period=label))


def ground(answer: Any, tool_outputs: Iterable[Any], *, question_supported: bool = True,
           coverage: dict | None = None, turn_id: str = "turn") -> Grounding:
    """Decide what to show for one answer. Never raises; any failure is insufficient_evidence.

        ground("You spent $12.00 at Starbucks.", [starbucks])  -> source_backed, "$12.00" -> T1, T2
        ground("You spent $45 at Starbucks.", [starbucks])     -> insufficient_evidence + facts
        ground("$0", [], coverage={"status": "missing", "label": "September 2024"})
                                                               -> missing_coverage

    coverage is month_coverage()'s dict. None means nobody checked, so the note says so.
    """
    try:
        if not question_supported:
            return unsupported()
        status = "unknown" if coverage is None else coverage["status"]
        if status not in ("full", "partial", "unknown", "missing"):
            raise ValueError("unknown coverage status")
        if status == "missing":
            return missing(coverage["label"])
        note = COPY["unknown_note"] if coverage is None else coverage.get("note")
        outputs = [_plain(o) for o in tool_outputs]
        check = verify_and_log(answer, outputs, turn_id_for(outputs, turn_id))
        if not check.ok:
            return insufficient(facts_from(outputs), coverage_note=note,
                                blocked_count=len(check.unsupported))
        if not facts_from(outputs) and not check.claims:
            return insufficient(coverage_note=note)      # no numbers and no evidence either
        return Grounding(SOURCE_BACKED, check.display_text, coverage_note=note,
                         claims=locate_claims(check.claims, outputs))
    except Exception as error:  # fail closed: the raw answer must never be the fallback
        LOG.error("grounding failed turn=%s error=%s", turn_id, type(error).__name__)
        return insufficient()


def ground_error(error: BaseException) -> Grounding:
    """State for a question that never reached a tool. Only the parser's own text is shown."""
    if isinstance(error, questions.MissingMonthError):
        return missing(month_label(error.month))
    if isinstance(error, questions.QuestionError):
        return unsupported(str(error))
    LOG.error("question failed error=%s", type(error).__name__)
    return insufficient()


# ---------------------------------------------------------------------------
# Ask Compass answers (questions.Answer)
# ---------------------------------------------------------------------------

def rows_total_cents(answer: questions.Answer) -> int:
    """Recompute an answer's amount from the rows its Sources table lists."""
    total = sum(row.amount_cents for row in answer.included_rows)
    return total if answer.request.tool in {"get_income", "get_surplus"} else -total
    # Rows are signed (money in is positive); the other tools report spending as positive.


def ground_answer(text: Any, answer: questions.Answer, *, coverage: dict | None = None) -> Grounding:
    """ground() for an Ask Compass answer, after checking its rows add up to its amount."""
    turn_id = f"ask:{answer.request.tool}:{answer.request.month}"
    if rows_total_cents(answer) != answer.amount_cents:
        LOG.error("sources do not reconcile turn=%s", turn_id)
        return insufficient()
    return ground(text, [questions.answer_tool_output(answer)], coverage=coverage, turn_id=turn_id)


def shared_copy() -> dict:
    """What docs/grounding-states.json must contain."""
    return {"states": list(STATES), "copy": COPY, "examples": list(EXAMPLES)}


__all__ = [
    "COPY", "EXAMPLES", "STATES", "Grounding", "LocatedClaim", "Source", "facts_from", "ground",
    "ground_answer", "ground_error", "locate_claims", "month_coverage", "rows_total_cents",
    "shared_copy",
]
