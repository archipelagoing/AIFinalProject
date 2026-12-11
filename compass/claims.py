"""Claim verifier for assistant answers (CMP-1121-D2-03, ticket 14).

The model may write the sentence, but every number in it must come from a tool result of
the same turn. This module finds the numeric claims in an answer (money, percentages and
counted things), collects the values the turn's tool outputs allow, and blocks the whole
answer if any claim is not an exact match. A blocked answer is replaced by a safe fallback
built only from the tool output.

    outputs = [{"result_id": "res_4f1c9a2b7e01", "total_spending_cents": 1200,
                "expense_count": 2, "average_expense_cents": 600,
                "evidence_ids": ["T1", "T2"]}]
    verify("You spent $12.00 at Starbucks.", outputs).ok        -> True
    verify("You spent $45 at Starbucks.", outputs).ok           -> False ($45 not returned)
    verify("Starbucks and Amazon came to $37.00.", ...).ok      -> False (model added numbers)

Rules (Week 2 guide, ticket 14, "Critical, non-negotiable components"):
  - Every money amount, percentage and counted claim is checked.
  - Exact matching, no tolerance: "$12" = 1200 cents, never 1199; "118%" != "118.2".
  - Only TRACED values count: a value is allowed only if it sits in a tool output (or part
    of one) carrying evidence_ids or a result_id.
  - Blocked answers are never shown; there is always a safe fallback.
  - No arithmetic on allowed values: if the tool didn't return the number, the model can't
    say it.

Decisions made in this ticket (see pr_message_ticket14.md):
  - Values are compared as absolute values ("a refund of $15.00" vs +1500, "you spent
    $5.75" vs -575, "-56.7%" vs pct_change "-56.7").
  - Values inside an "excluded" list are NOT allowed: an excluded transfer amount is not a
    spending fact the model may quote.
  - Counts are unit-aware: "purchases"/"visits" need expense_count, visit_count or based_on;
    "refunds" need refund_count; "transactions" need count. SummaryLine.count includes
    refunds (Amazon count=2 = 1 expense + 1 refund), so "2 purchases at Amazon" is blocked.
  - The whole answer is replaced when any claim fails (Gate 5, CMP-1126-D2-02, may refine
    this to per-claim display using Verification.unsupported and the claim positions).

Float-free: listed in tests/python/test_no_floats.py MONEY_FILES.
"""

from __future__ import annotations

import calendar
import logging
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable

from compass.money import format_cents, parse_amount

LOG = logging.getLogger("compass.claims")

# ---------------------------------------------------------------------------
# Claim extraction
# ---------------------------------------------------------------------------

MINUS = "-\u2212"
# "-" and U+2212 (the minus sign format_money() in contracts.py prints).

MONEY = re.compile(rf"[{MINUS}]?\$\s?\d[\d,]*(?:\.\d+)*")
# "$12", "$12.00", "-$5.75", "\u2212$5.75", "$1,963.00", "$ 12". "(?:\.\d+)*" also swallows
# malformed "$12.5.0" whole, so parse_amount rejects it instead of it passing as "$12.5".
MONEY_K = re.compile(rf"[{MINUS}]?\$\s?\d[\d,]*(?:\.\d+)*\s?[kKmM]\b")
# "$1.2k" / "$3M": shorthand nobody can match exactly to cents -> always unsupported.
NOT_PART_OF_TOKEN = r"(?<![#\w.,$])"
# A number glued to "#", a letter/digit, "." or "," is part of something else: "#1234" is a
# store number, "v2" a label, "1.2.3" a version. Such text is never read as a claim.
MONEY_WORDS = re.compile(rf"{NOT_PART_OF_TOKEN}[{MINUS}]?\b\d[\d,]*(?:\.\d+)?\s?(?:dollars?|USD|bucks)\b",
                         re.IGNORECASE)
# "12 dollars", "12.50 USD": models write these too; same exact rule.
PERCENT = re.compile(rf"{NOT_PART_OF_TOKEN}[{MINUS}]?\b\d+(?:\.\d+)?\s?(?:%|percent\b|per cent\b)", re.IGNORECASE)

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20,
}
# Spelled numbers are checked too, so "three visits" can't dodge the check.

COUNT_UNITS = {
    "purchase": "purchases", "purchases": "purchases",
    "visit": "purchases", "visits": "purchases",
    "times": "purchases",   # "visited 3 times"; singular "time" left out ("at one time")
    "expense": "purchases", "expenses": "purchases",
    "refund": "refunds", "refunds": "refunds",
    "transaction": "transactions", "transactions": "transactions",
}
# Unit word -> unit group. The group decides which count fields may support the claim.

COUNT = re.compile(
    NOT_PART_OF_TOKEN + r"\b(\d+|" + "|".join(NUMBER_WORDS) + r")\s+(" + "|".join(COUNT_UNITS) + r")\b",
    re.IGNORECASE,
)

COUNT_KEYS_BY_UNIT = {
    "purchases": frozenset({"expense_count", "visit_count", "based_on"}),
    "refunds": frozenset({"refund_count"}),
    "transactions": frozenset({"count", "transaction_count"}),
}
# expense_count (ticket 4) = expense rows; visit_count (ticket 12 awards); based_on
# (ticket 10 What If); refund_count (ticket 4); count = len(evidence_ids) (all rows).
COUNT_KEYS = frozenset().union(*COUNT_KEYS_BY_UNIT.values())

SHARE_KEYS = frozenset({"shares", "category_shares"})
# Ticket 13's wrapped output keeps shares as {"Coffee": "32.4", ...}: the values are
# percentages even though the keys are category names.


@dataclass(frozen=True, slots=True)
class Claim:
    """One numeric claim found in answer text.

    kind  "money" | "percent" | "count"
    value abs cents (int) for money, abs Decimal for percent, int for count;
          None if the text can't be read exactly ("$1.2k") -> always unsupported.
    unit  count unit group ("purchases" | "refunds" | "transactions"), else None.
    """
    kind: str
    text: str
    start: int
    end: int
    value: int | Decimal | None
    unit: str | None = None

    def to_dict(self) -> dict:
        value = self.value
        return {"kind": self.kind, "text": self.text, "start": self.start, "end": self.end,
                "value": str(value) if isinstance(value, Decimal) else value,
                "unit": self.unit}


def _money_value(text: str) -> int | None:
    """'$1,963.00' -> 196300; '-$5.75' -> 575 (abs); unreadable -> None."""
    digits = re.sub(r"(?i)dollars?|usd|bucks", "", text)
    digits = digits.replace("$", "").replace("\u2212", "").replace("-", "").strip()
    try:
        return abs(parse_amount(digits))
    except (ValueError, TypeError):
        return None


def _percent_value(text: str) -> Decimal | None:
    number = re.match(r"[\-\u2212]?\s*(\d+(?:\.\d+)?)", text)
    try:
        return abs(Decimal(number.group(1))) if number else None
    except InvalidOperation:
        return None


def extract_claims(text: str) -> list[Claim]:
    """Every money, percent and count claim in text, in text order.

        extract_claims("You spent $12.00 at Starbucks.")
            -> [Claim("money", "$12.00", 10, 16, 1200)]
        extract_claims("That's 2 visits, averaging $6.00.")
            -> [Claim("count", "2 visits", ..., 2, "purchases"), Claim("money", "$6.00", ..., 600)]
        extract_claims("In 2026 you did well.")  -> []   (a year is not a claim)
        extract_claims("STARBUCKS #1234")        -> []   (a store number is not a claim)
    """
    if not isinstance(text, str):
        raise TypeError("answer text must be a string")
    claims: list[Claim] = []
    taken: list[tuple[int, int]] = []

    def free(start: int, end: int) -> bool:
        return all(end <= s or start >= e for s, e in taken)

    def add(claim: Claim) -> None:
        claims.append(claim)
        taken.append((claim.start, claim.end))

    # Order matters: longer / more specific money forms first, so "$1.2k" isn't read as
    # "$1.2", and a money span is never also read as a percent or count.
    for m in MONEY_K.finditer(text):
        add(Claim("money", m.group(), m.start(), m.end(), None))
    for pattern in (MONEY, MONEY_WORDS):
        for m in pattern.finditer(text):
            if free(m.start(), m.end()):
                add(Claim("money", m.group(), m.start(), m.end(), _money_value(m.group())))
    for m in PERCENT.finditer(text):
        if free(m.start(), m.end()):
            add(Claim("percent", m.group(), m.start(), m.end(), _percent_value(m.group())))
    for m in COUNT.finditer(text):
        if free(m.start(), m.end()):
            word = m.group(1).casefold()
            number = NUMBER_WORDS[word] if word in NUMBER_WORDS else int(word)
            add(Claim("count", m.group(), m.start(), m.end(), number,
                      COUNT_UNITS[m.group(2).casefold()]))
    return sorted(claims, key=lambda c: c.start)


# ---------------------------------------------------------------------------
# Allowed values
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class AllowedValues:
    """Values the turn's traced tool outputs allow the model to state."""
    cents: frozenset[int] = frozenset()
    pcts: frozenset[Decimal] = frozenset()
    counts_by_key: tuple[tuple[str, frozenset[int]], ...] = ()

    def counts_for(self, unit: str | None) -> frozenset[int]:
        keys = COUNT_KEYS_BY_UNIT.get(unit or "", frozenset())
        found: set[int] = set()
        for key, values in self.counts_by_key:
            if key in keys:
                found |= values
        return frozenset(found)


def _plain(output: Any) -> Any:
    """Pydantic results -> plain JSON-like data; dicts/lists pass through."""
    dump = getattr(output, "model_dump", None)
    if callable(dump):
        return dump(mode="json")
    return output


def _is_traced(node: dict) -> bool:
    return bool(node.get("evidence_ids") or node.get("result_id"))


def _pct(value: Any) -> Decimal | None:
    if type(value) is int:
        return abs(Decimal(value))
    if isinstance(value, Decimal):
        return abs(value)
    if isinstance(value, str):
        try:
            return abs(Decimal(value.replace("\u2212", "-")))
        except InvalidOperation:
            return None
    return None
    # floats are refused on purpose: a float percentage is not an exact value.


def allowed_values(tool_outputs: Iterable[Any]) -> AllowedValues:
    """Collect cents, percentages and counts from outputs that carry evidence.

        allowed_values([{"result_id": "res_4f1c9a2b7e01", "total_spending_cents": 1200,
                         "expense_count": 2, "average_expense_cents": 600,
                         "evidence_ids": ["T1", "T2"]}])
            -> cents {1200, 600}, counts expense_count {2}
        the same dict without result_id and evidence_ids -> nothing allowed

    "Traced" switches on at any dict with non-empty evidence_ids or a result_id and stays
    on for everything inside it. Nothing under an "excluded" key is allowed.
    """
    if isinstance(tool_outputs, (str, bytes)) or not isinstance(tool_outputs, Iterable):
        raise ValueError("tool_outputs must be a list of tool results")
    cents: set[int] = set()
    pcts: set[Decimal] = set()
    counts: dict[str, set[int]] = {}

    def walk(node: Any, traced: bool, depth: int) -> None:
        if depth > 50:
            raise ValueError("tool output nested too deeply")
        if isinstance(node, dict):
            traced = traced or _is_traced(node)
            for key, value in node.items():
                key = str(key)
                if key == "excluded":
                    continue
                if traced and type(value) is int and key.endswith("_cents"):
                    cents.add(abs(value))
                elif traced and type(value) is int and key in COUNT_KEYS:
                    counts.setdefault(key, set()).add(value)
                elif traced and ("pct" in key or "percent" in key) and value is not None \
                        and not isinstance(value, (dict, list, tuple)):
                    pct = _pct(value)
                    if pct is not None:
                        pcts.add(pct)
                elif traced and key in SHARE_KEYS and isinstance(value, dict):
                    for share in value.values():
                        pct = _pct(share)
                        if pct is not None:
                            pcts.add(pct)
                else:
                    walk(value, traced, depth + 1)
        elif isinstance(node, (list, tuple)):
            for item in node:
                walk(item, traced, depth + 1)

    for output in tool_outputs:
        walk(_plain(output), False, 0)
    return AllowedValues(
        frozenset(cents), frozenset(pcts),
        tuple(sorted((k, frozenset(v)) for k, v in counts.items())),
    )


# ---------------------------------------------------------------------------
# Verification and fallback
# ---------------------------------------------------------------------------

FALLBACK_HEADER = "I couldn't verify part of that answer, so here's what your data shows:"
NO_EVIDENCE_TEXT = ("Compass cannot establish a reliable answer from the available evidence. "
                    "It will not estimate or invent a result.")
# Same wording as chat_safety.STATES["uncertain"]; no numbers, so it always passes.


@dataclass(frozen=True, slots=True)
class Verification:
    ok: bool
    display_text: str
    claims: tuple[Claim, ...] = ()
    unsupported: tuple[Claim, ...] = ()
    used_fallback: bool = False

    def to_dict(self) -> dict:
        return {"ok": self.ok, "display_text": self.display_text,
                "used_fallback": self.used_fallback,
                "claims": [c.to_dict() for c in self.claims],
                "unsupported": [c.text for c in self.unsupported]}


def is_supported(claim: Claim, allowed: AllowedValues) -> bool:
    if claim.value is None:
        return False
    if claim.kind == "money":
        return claim.value in allowed.cents
    if claim.kind == "percent":
        return claim.value in allowed.pcts
    if claim.kind == "count":
        return claim.value in allowed.counts_for(claim.unit)
    return False


def _period_label(period: Any) -> str | None:
    """{"start": "2026-10-01", "end": "2026-11-01"} -> "October 2026" (a full month);
    otherwise "2026-10-01 to 2026-10-14" (end is exclusive)."""
    if not isinstance(period, dict):
        return None
    start, end = str(period.get("start", "")), str(period.get("end", ""))
    whole = re.fullmatch(r"(\d{4})-(\d{2})-01", start)
    if whole:
        year, month = int(whole[1]), int(whole[2])
        nxt = f"{year + month // 12:04d}-{month % 12 + 1:02d}-01"
        if end == nxt:
            return f"{calendar.month_name[month]} {year}"
    return f"{start} to {end} (end excluded)" if start and end else None


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def _summary_sentence(out: dict) -> str | None:
    """One plain sentence from one traced output, using only its own values."""
    period = _period_label(out.get("period"))
    where = f", {period}" if period else ""
    lines = out.get("lines")
    if isinstance(lines, list) and len(lines) == 1 and isinstance(lines[0], dict):
        line = lines[0]
        if type(line.get("spending_cents")) is int:
            text = f"{line.get('key', 'Spending')}{where}: {format_cents(line['spending_cents'])}"
            if type(line.get("expense_count")) is int:
                text += f" across {_plural(line['expense_count'], 'purchase')}"
            return text + "."
    if type(out.get("total_spending_cents")) is int:
        text = f"Total spending{where}: {format_cents(out['total_spending_cents'])}"
        if type(out.get("expense_count")) is int:
            text += f" across {_plural(out['expense_count'], 'purchase')}"
        return text + "."
    if "delta_cents" in out:
        name = out.get("name") or "Spending"
        a, b = out.get("a") or {}, out.get("b") or {}
        parts = []
        for side in (a, b):
            label = _period_label(side.get("period")) or "period"
            total = side.get("total_cents")
            parts.append(f"{label} {format_cents(total)}" if type(total) is int
                         else f"{label} has no imported data")
        text = f"{name}: " + " vs ".join(parts)
        if out.get("pct_change") is not None:
            text += f" ({out['pct_change']}%)"
        return text + "."
    if type(out.get("net_cents")) is int and type(out.get("income_cents")) is int:
        return (f"Net recorded cash flow{where}: income {format_cents(out['income_cents'])}, "
                f"spending {format_cents(out.get('spending_cents', 0))}, "
                f"net {format_cents(out['net_cents'])}.")
    if type(out.get("amount_cents")) is int:
        label = out.get("label") or "Result"
        text = f"{label}{where}: {format_cents(out['amount_cents'])}"
        if type(out.get("count")) is int:
            text += f" across {_plural(out['count'], 'transaction')}"
        return text + "."
    return None


def fallback_text(tool_outputs: Iterable[Any]) -> str:
    """Safe text built only from traced tool outputs (never from the model's answer).

        fallback_text([merchant_summary Starbucks October])
            -> "I couldn't verify part of that answer, so here's what your data shows:
                Starbucks, October 2026: $12.00 across 2 purchases. [Show sources]"
        fallback_text([])  -> the "cannot establish a reliable answer" text (no numbers)
    """
    sentences = []
    for output in tool_outputs:
        out = _plain(output)
        if isinstance(out, dict) and _is_traced(out):
            sentence = _summary_sentence(out)
            if sentence:
                sentences.append(sentence)
    if not sentences:
        return NO_EVIDENCE_TEXT
    return FALLBACK_HEADER + " " + " ".join(sentences) + " [Show sources]"


def verify(answer: Any, tool_outputs: Iterable[Any]) -> Verification:
    """Check every numeric claim in answer against this turn's tool outputs.

        verify("You spent $12 at Starbucks.", [starbucks]).ok            -> True
        verify("You spent $45 at Starbucks.", [starbucks])
            -> ok False, unsupported ("$45",), display_text = fallback_text([starbucks])

    Fails closed: a non-string answer, an empty answer or an unreadable tool output all
    give ok=False and the fallback (or the no-evidence text).
    """
    try:
        outputs = [_plain(o) for o in tool_outputs]
        allowed = allowed_values(outputs)
    except (ValueError, TypeError, RecursionError):
        return Verification(False, NO_EVIDENCE_TEXT, used_fallback=True)
    if not isinstance(answer, str) or not answer.strip():
        return Verification(False, fallback_text(outputs), used_fallback=True)
    claims = tuple(extract_claims(answer))
    unsupported = tuple(c for c in claims if not is_supported(c, allowed))
    if unsupported:
        return Verification(False, fallback_text(outputs), claims, unsupported, True)
    return Verification(True, answer, claims)


def verify_and_log(answer: Any, tool_outputs: Iterable[Any], turn_id: str) -> Verification:
    """verify() plus one log line when something is blocked: claim text and turn id only,
    never merchants, descriptions or row amounts (guide: privacy of blocked-claim logs)."""
    result = verify(answer, tool_outputs)
    if not result.ok:
        LOG.warning("blocked answer turn=%s unsupported=%s", turn_id,
                    [c.text for c in result.unsupported] or ["<unverifiable answer>"])
    return result


def turn_id_for(tool_outputs: Iterable[Any], fallback: str = "turn") -> str:
    """Stable turn id from the outputs' result_ids (no user text): 'res_a+res_b'."""
    ids = []
    for output in tool_outputs:
        out = _plain(output)
        if isinstance(out, dict) and isinstance(out.get("result_id"), str):
            ids.append(out["result_id"])
    return "+".join(ids) or fallback


__all__ = [
    "AllowedValues", "Claim", "Verification", "allowed_values", "extract_claims",
    "fallback_text", "is_supported", "turn_id_for", "verify", "verify_and_log",
]
