"""Exact-cent, pure What If? calculations and conservative historical rent evidence."""

# HOW THIS FILE RELATES TO THE REPO (ticket 10 change)
#   Goes to:   git_repo/compass/scenarios.py (an EDIT, not a new file)
#   Change for CMP-1119-D2-03 (ticket 10): the "fewer purchases" What If is ADDED at the
#   bottom (what_if and its text helpers). The rent scenario above it (ScenarioInputs,
#   identify_rent, calculate_scenario) is not changed, so test_phase4.py behaves as before.
#   Change for CMP-1119-D2-02 (ticket 11): "Guess the Damage" is ADDED at the very bottom
#   (score_guess, reveal_steps, guess_target and their text helpers). Nothing above it changes.

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
import re

from compass.analytics import ledger
from compass.contracts import Transaction, TransactionType, validate_cents
from compass.evidence import coverage_for
from compass.money import (SPENDING_KINDS, average_cents, excluded_from_spending, format_cents, kind_of,
                           parse_amount, spending_cents, spending_label)
from compass.overview import month_label, month_period
from compass.periods import period_status
from compass.tool_contracts import DateRange


@dataclass(frozen=True, slots=True)
class ScenarioInputs:
    baseline_surplus_cents: int
    new_rent_cents: int
    rent_mode: Literal["replace", "additional"]
    existing_rent_cents: int | None
    added_spending_cents: int = 0
    income_adjustment_cents: int = 0
    savings_target_cents: int | None = None
    starting_balance_cents: int | None = None

    def __post_init__(self) -> None:
        for value in (self.baseline_surplus_cents, self.new_rent_cents, self.added_spending_cents, self.income_adjustment_cents):
            validate_cents(value)
        if self.new_rent_cents < 0 or self.added_spending_cents < 0:
            raise ValueError("New rent and added spending must be nonnegative.")
        if self.rent_mode not in ("replace", "additional"):
            raise ValueError("Choose replace or additional rent.")
        if self.existing_rent_cents is not None:
            validate_cents(self.existing_rent_cents)
            if self.existing_rent_cents < 0:
                raise ValueError("Existing rent cannot be negative.")
        if self.rent_mode == "replace" and self.existing_rent_cents is None:
            raise ValueError("Replacement mode requires confirmed existing rent.")
        if self.savings_target_cents is not None:
            validate_cents(self.savings_target_cents)
            if self.savings_target_cents < 0:
                raise ValueError("Savings target must be nonnegative.")
        if self.starting_balance_cents is not None:
            validate_cents(self.starting_balance_cents)


@dataclass(frozen=True, slots=True)
class RentEvidence:
    candidates: tuple[Transaction, ...]

    @property
    def existing_rent_cents(self) -> int | None:
        return -self.candidates[0].amount_cents if len(self.candidates) == 1 else None


def identify_rent(rows) -> RentEvidence:
    """Never substitute the Housing category total for an identifiable rent charge.

    Explicit Rent/Housing-Rent categories identify rent; broad Housing requires
    the whole word 'rent' in the description. Effective labels govern eligibility.
    Multiple candidates require user confirmation even when their amounts match.
    """
    candidates = []
    for row in rows:
        category = row.effective_category.strip().casefold()
        if (row.effective_type == TransactionType.EXPENSE
                and (category in {"rent", "housing/rent"}
                     or (category == "housing" and re.search(r"\brent\b", row.description, re.I)))):
            candidates.append(row)
    return RentEvidence(tuple(sorted(candidates, key=lambda row: (row.posted_date, row.id))))


@dataclass(frozen=True, slots=True)
class CumulativeMonth:
    month_number: int
    cumulative_change_cents: int
    starting_value_plus_change_cents: int


@dataclass(frozen=True, slots=True)
class ScenarioResult:
    inputs: ScenarioInputs
    rent_delta_cents: int
    projected_surplus_cents: int
    difference_from_baseline_cents: int
    six_month_static_cents: int
    savings_target_gap_cents: int | None
    cumulative_months: tuple[CumulativeMonth, ...]


def calculate_scenario(inputs: ScenarioInputs) -> ScenarioResult:
    """All outputs validated before returning; no DB writes or monetary floats."""
    rent_delta = validate_cents(inputs.new_rent_cents - inputs.existing_rent_cents
                                if inputs.rent_mode == "replace" else inputs.new_rent_cents)
    projected = validate_cents(inputs.baseline_surplus_cents + inputs.income_adjustment_cents
                               - inputs.added_spending_cents - rent_delta)
    difference = validate_cents(projected - inputs.baseline_surplus_cents)
    six_month = validate_cents(6 * projected)
    gap = (None if inputs.savings_target_cents is None
           else validate_cents(projected - inputs.savings_target_cents))
    cumulative = ()
    if inputs.starting_balance_cents is not None:
        cumulative = tuple(CumulativeMonth(number, validate_cents(number * projected),
                            validate_cents(inputs.starting_balance_cents + number * projected))
                           for number in range(1, 7))
    return ScenarioResult(inputs, rent_delta, projected, difference, six_month, gap, cumulative)


# ---------------------------------------------------------------------------
# Ticket CMP-1119-D2-03 (Gate 3, Wrapped Alpha): What If? tool and scenario widget.
# Acceptance: "Conditional values exact and transparent."
#
#   "What if I bought k fewer coffees a week for w weeks?"
#   change_cents = k * average purchase * weeks          (README: M = k * e)
#
# RULES
#   k      whole number, -50..50. Positive = fewer purchases (saved), negative = more (extra spent).
#   weeks  whole number, 1..52.
#   Bad input is REJECTED with ValueError, never clamped.
#   The average is GROSS: expense rows only. Refunds, transfers, income and unknown are left out,
#   so one refund can't drag the "typical purchase" down.
#   The only rounding is inside money.average_cents (Decimal, half-up). change_cents is exact
#   integer arithmetic on that average.
#   No purchases for the entity -> status "no_data" (a fact, not an error). Never a guess.
#   Every result carries the inputs, the average, how many purchases it is based on, the
#   transaction IDs behind it, the assumptions and the disclaimer.
#
# WORKED EXAMPLE (synthetic_oct.json, October, Starbucks: T1 $5.75 + T2 $6.25)
#   k = 2,  weeks = 4  -> average $6.00 from 2 purchases; 2 x 600 x 4 =  4800 -> "You'd save $48.00"
#   k = 0,  weeks = 4  ->  0                                            -> "You'd save $0.00"
#   k = -1, weeks = 2  -> -1 x 600 x 2 = -1200                          -> "You'd spend extra $12.00"
#   Trader Joe's (no October purchases)                                 -> status "no_data"
#   k = 2.5 or k = 99                                                   -> ValueError, before any math
# ---------------------------------------------------------------------------

DISCLAIMER = "A what-if calculation from your past spending, not a forecast or financial advice."
K_MIN, K_MAX = -50, 50
WEEKS_MIN, WEEKS_MAX = 1, 52
WHAT_IF_FIELDS = ("merchant", "category")      # what the average can be taken over


def _check_whole(name: str, value, low: int, high: int) -> None:
    """type(...) is int, not isinstance: True/False are ints in Python and must be rejected too."""
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be a whole number from {low} to {high}")


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def what_if_options(rows, entity_field: str) -> list[str]:
    """Merchants (or categories) with at least one purchase, sorted, for the widget's picker.

        October T1-T6, "merchant" -> ['Amazon', 'Starbucks']   (refunds/transfers/income never listed)
    """
    if entity_field not in WHAT_IF_FIELDS:
        raise ValueError("entity_field must be 'merchant' or 'category'")
    return sorted({getattr(r, entity_field) for r in rows if kind_of(r) == "expense"})


def what_if(rows, *, entity_field: str, entity: str, k: int, weeks: int) -> dict:
    """Exact what-if for k fewer (or more) purchases a week, from one month's rows.

    rows: LedgerRow list from analytics.ledger(con, start, end) - corrections and merchant
    names already applied. Pure function: no database, no clock, no randomness, no writes.

        what_if(oct_rows, entity_field="merchant", entity="Starbucks", k=2, weeks=4)
        -> {"status": "ok", "average_cents": 600, "based_on": 2, "change_cents": 4800,
            "evidence_ids": ["T1", "T2"], ...}
    change_cents > 0 means money saved; < 0 means extra spent.
    """
    # 1. Validate, in a fixed order, so the same bad input always gives the same message.
    if entity_field not in WHAT_IF_FIELDS:
        raise ValueError("entity_field must be 'merchant' or 'category'")
    if type(entity) is not str or not entity.strip():
        raise ValueError("entity must be a non-empty name")
    _check_whole("k", k, K_MIN, K_MAX)
    _check_whole("weeks", weeks, WEEKS_MIN, WEEKS_MAX)

    base = {"entity_field": entity_field, "entity": entity, "k": k, "weeks": weeks,
            "disclaimer": DISCLAIMER}

    # 2. Purchases only (gross). A refunds-only merchant has nothing to average.
    matches = sorted((r for r in rows if getattr(r, entity_field) == entity and kind_of(r) == "expense"),
                     key=lambda r: (r.posted_date, r.id))
    if not matches:
        return {"status": "no_data", **base}

    # 3. Integer cents throughout. Expenses are negative in bank data, so negate to a positive spend.
    gross = validate_cents(-sum(r.amount_cents for r in matches))
    average = average_cents(gross, len(matches))          # the one rounding step (half-up)
    change = validate_cents(k * average * weeks)

    # 4. Everything needed to show, check and recompute the number travels with it.
    return {
        "status": "ok",
        **base,
        "average_cents": average,
        "based_on": len(matches),
        "gross_cents": gross,
        "change_cents": change,
        "evidence_ids": [r.id for r in matches],
        "assumptions": what_if_assumptions(average, k, weeks),
    }


def what_if_assumptions(average: int, k: int, weeks: int) -> list[str]:
    """The conditions the number depends on, in plain words (shown next to the result, never hidden)."""
    how_often = _plural(k, "fewer purchase") if k >= 0 else _plural(-k, "more purchase")
    return [
        f"Each purchase costs your average of {format_cents(average)}",
        f"{how_often} every week for {_plural(weeks, 'week')}",
        "Refunds are not counted in the average",
    ]


def what_if_label(result: dict) -> str:
    """Metric label: "You'd save" for change >= 0, "You'd spend extra" for change < 0."""
    return "You'd save" if result["change_cents"] >= 0 else "You'd spend extra"


def what_if_amount_text(result: dict) -> str:
    """The metric value. The label carries the direction, so the amount is shown positive: '$48.00'."""
    return format_cents(abs(result["change_cents"]))


def what_if_basis_text(result: dict) -> str:
    """'Based on your average Starbucks purchase of $6.00 across 2 purchases.'"""
    return (f"Based on your average {result['entity']} purchase of {format_cents(result['average_cents'])} "
            f"across {_plural(result['based_on'], 'purchase')}.")


def what_if_sentence(result: dict) -> str:
    """One exact, conditional sentence for a card or a model reply. Never 'about'.

        "If each purchase costs $6.00, 2 fewer purchases every week for 4 weeks would save $48.00."
    """
    verb = "save" if result["change_cents"] >= 0 else "cost an extra"
    return (f"If each purchase costs {format_cents(result['average_cents'])}, "
            f"{result['assumptions'][1]} would {verb} {what_if_amount_text(result)}.")


# ---------------------------------------------------------------------------
# Ticket CMP-1119-D2-02 (Gate 3, Wrapped Alpha): Guess the Damage engine.
# Acceptance: "$80 vs $143 yields $63; edge cases tested."
#
#   The user guesses what a month (or one category in a month) cost them; the reveal shows the
#   real amount and how far off they were.            (README: G = |S^ - S|, G% = 100 G / S)
#
# RULES
#   actual       = money.spending_cents of the month's rows: expenses minus refunds, POSITIVE.
#                  Transfers, income and unknown rows are left out (and listed as excluded).
#   abs error    = |guess - actual|, exact integer cents.
#   rel error    = abs error * 100 / ACTUAL (not the guess), Decimal, half-up to 1 decimal.
#                  actual = $0 (a full month with no spending) -> "n/a".
#   verdict      = <= 10.0% "Spot on", <= 25.0% "Close", otherwise "Way off" - decided on the
#                  ROUNDED percentage, so "10.0%" and "Spot on" always agree.
#   guess text   = parsed by money.parse_amount ("$80", "80", "80.00" -> 8000). Unparseable,
#                  negative, scientific ("1e3") or over $1,000,000 -> ValueError, never clamped.
#   playable     = only a FULL month (complete import coverage). A missing month, a partial month
#                  ("October so far"), a month with rows but no coverage record, and a net-refund
#                  month are not offered at all - the game is a fair surprise, not a trick.
#
# WORKED EXAMPLE
#   guess "$80" vs actual $143.00  -> off by $63.00, 6300 * 100 / 14300 = 44.06 -> 44.1%, "Way off"
#   guess "$30" vs October $37.00  -> off by $7.00,   700 * 100 / 3700  = 18.92 -> 18.9%, "Close"
#   guess "37"  vs October $37.00  -> off by $0.00, 0.0%, "Spot on"
#   guess "$20" vs a full $0 month -> off by $20.00, relative error "n/a"
#   "abc", "-5", "5.755"           -> ValueError, before any math
# ---------------------------------------------------------------------------

GUESS_HELP = "Type an amount like $80 or 80.00."
GUESS_NEGATIVE = "A guess can't be negative."
MAX_GUESS_CENTS = 100_000_000                  # $1,000,000.00
GUESS_TOO_BIG = f"Type a guess of at most {format_cents(MAX_GUESS_CENTS)}."
SPOT_ON_PCT = Decimal(10)
CLOSE_PCT = Decimal(25)
VERDICTS = ("Spot on", "Close", "Way off", "n/a")
REVEAL_FRAMES = 20                             # count-up frames in the animated reveal
REVEAL_FRAMES_MAX = 60
GUESS_SCOPES = ("month", "category")

# Why a month isn't offered as a game, in plain words for the card.
NOT_OFFERED_TEXT = {
    "no_data": "There's no imported data for {label}, so there's nothing to guess.",
    "partial_month": "{label} isn't complete in your imported statements yet, so the game would not be fair.",
    "no_coverage": "We can't tell whether {label} is complete in your statements, so it isn't offered as a game.",
    "net_refund": "Refunds outweighed purchases in {label} ({amount}), so there's no spending to guess.",
    "no_category_spending": "No {category} spending in {label}, so there's nothing to guess.",
}
_STATUS_REASON = {"missing": "no_data", "partial": "partial_month", "unknown": "no_coverage"}


def parse_guess(guess_text) -> int:
    """The user's guess as integer cents, or ValueError with a message the card can show as-is.

        parse_guess("$80") -> 8000      parse_guess(" 1,234.56 ") -> 123456      parse_guess("$0") -> 0
        parse_guess("abc"), parse_guess("5.755"), parse_guess(""), parse_guess(80) -> ValueError(GUESS_HELP)
        parse_guess("-5")  -> ValueError(GUESS_NEGATIVE)
        parse_guess("1e3") -> ValueError(GUESS_HELP)   (parse_amount would read it as $1,000.00)
    """
    if type(guess_text) is not str or "e" in guess_text.lower():
        raise ValueError(GUESS_HELP)
    try:
        cents = parse_amount(guess_text)
    except (TypeError, ValueError):
        raise ValueError(GUESS_HELP) from None
    if cents < 0:
        raise ValueError(GUESS_NEGATIVE)
    if cents > MAX_GUESS_CENTS:
        raise ValueError(GUESS_TOO_BIG)
    return validate_cents(cents)


def score_guess(guess_text, actual_cents: int) -> dict:
    """Exact score for one guess. Pure function: no database, no clock, no randomness.

        score_guess("$80", 14300)
        -> {"guess_cents": 8000, "actual_cents": 14300, "abs_error_cents": 6300,
            "rel_error_pct": Decimal("44.1"), "rel_error_text": "44.1%",
            "verdict": "Way off", "direction": "under"}
    """
    # 1. The actual is a recorded spending total: whole cents, never negative (net-refund months
    #    are stopped earlier by guess_target). Checked first so a bad caller can't get a score.
    if type(actual_cents) is not int or actual_cents < 0:
        raise ValueError("actual_cents must be a whole number of cents, 0 or more")
    guess = parse_guess(guess_text)

    # 2. Integer cents throughout; one Decimal division, rounded once, half-up.
    abs_err = validate_cents(abs(guess - actual_cents))
    if actual_cents == 0:
        rel, verdict = None, "n/a"
    else:
        rel = (Decimal(abs_err) * 100 / actual_cents).quantize(Decimal("0.1"), ROUND_HALF_UP)
        verdict = "Spot on" if rel <= SPOT_ON_PCT else "Close" if rel <= CLOSE_PCT else "Way off"
    direction = "under" if guess < actual_cents else "over" if guess > actual_cents else "exact"
    return {
        "guess_cents": guess,
        "actual_cents": actual_cents,
        "abs_error_cents": abs_err,
        "rel_error_pct": rel,
        "rel_error_text": "n/a" if rel is None else f"{rel}%",
        "verdict": verdict,
        "direction": direction,
    }


def reveal_steps(actual_cents: int, n: int = REVEAL_FRAMES) -> list[int]:
    """Count-up values for the reveal animation. Integer math; the LAST value is exactly actual.

        reveal_steps(3700) -> [185, 370, 555, ..., 3515, 3700]      (20 values)
        reveal_steps(0)    -> [0, 0, ..., 0]
    """
    if type(actual_cents) is not int or actual_cents < 0:
        raise ValueError("actual_cents must be a whole number of cents, 0 or more")
    if type(n) is not int or not 1 <= n <= REVEAL_FRAMES_MAX:
        raise ValueError(f"n must be a whole number from 1 to {REVEAL_FRAMES_MAX}")
    return [actual_cents * i // n for i in range(1, n + 1)]
    # i = n -> actual * n // n == actual exactly, so the final frame is never off by a cent.


def guess_categories(rows) -> list[str]:
    """Categories with at least one spending row (expense or refund), sorted, for the card's picker.

        October T1-T6 -> ['Coffee', 'Shopping']        (Transfer and Income are never listed)
    """
    return sorted({r.category for r in rows if kind_of(r) in SPENDING_KINDS})


def guess_target_from_rows(rows, status: str, category: str | None = None) -> dict:
    """The "actual" side of the game from one month's rows and its coverage status. Pure function.

    status: periods.period_status(...) for the month - "full" | "partial" | "unknown" | "missing".

        October, "full"             -> {"status": "ok", "actual_cents": 3700,
                                        "evidence_ids": ["T1", "T2", "T3", "T4"],
                                        "excluded_ids": ["T5", "T6"], ...}
        November, "partial"         -> {"status": "not_offered", "reason": "partial_month"}
        a net-refund month, "full"  -> {"status": "not_offered", "reason": "net_refund", ...}
    """
    if category is not None and (type(category) is not str or not category.strip()):
        raise ValueError("category must be a non-empty name")
    base = {"scope": "month" if category is None else "category", "category": category}
    if status != "full":
        return {"status": "not_offered", "reason": _STATUS_REASON.get(status, "no_coverage"), **base}

    in_scope = sorted((r for r in rows if category is None or r.category == category),
                      key=lambda r: (r.posted_date, r.id))
    counted = [r for r in in_scope if kind_of(r) in SPENDING_KINDS]
    if category is not None and not counted:
        return {"status": "not_offered", "reason": "no_category_spending", **base}
    actual = validate_cents(spending_cents(counted))
    if actual < 0:
        return {"status": "not_offered", "reason": "net_refund", "actual_cents": actual,
                "spending_label": spending_label(actual), **base}
    return {
        "status": "ok",
        **base,
        "actual_cents": actual,
        "evidence_ids": [r.id for r in counted],
        "excluded_ids": excluded_from_spending(in_scope),
        "purchase_count": sum(1 for r in counted if kind_of(r) == "expense"),
        "refund_count": sum(1 for r in counted if kind_of(r) == "refund"),
    }


def guess_target(con, month: str, category: str | None = None) -> dict:
    """guess_target_from_rows for one month of the database ('2026-10'), corrections applied.

    Coverage comes from the import records (evidence.coverage_for + periods.period_status), so a
    month is only playable when the imported statements cover all of it.
    """
    start, end = month_period(month)
    rows = ledger(con, start, end)
    cov = coverage_for(con, DateRange(start=start, end=end))
    status = period_status(cov.covered_start, cov.complete, bool(rows))
    target = guess_target_from_rows(rows, status, category)
    target.update(month=month, month_label=month_label(month), period_status=status,
                  period={"start": start.isoformat(), "end": end.isoformat()})
    return target


def play_guess(target: dict, guess_text) -> dict:
    """Score a guess against a playable target; the result carries the evidence behind the actual.

        play_guess(guess_target(con, "2026-10"), "$30")
        -> {..., "abs_error_cents": 700, "rel_error_text": "18.9%", "verdict": "Close",
            "evidence_ids": ["T1", "T2", "T3", "T4"], "excluded_ids": ["T5", "T6"], ...}
    """
    if target.get("status") != "ok":
        raise ValueError("This month isn't offered as a game.")
    result = score_guess(guess_text, target["actual_cents"])
    for key in ("scope", "category", "evidence_ids", "excluded_ids", "purchase_count", "refund_count",
                "month", "month_label", "period"):
        if key in target:
            result[key] = target[key]
    return result


def guess_question(target: dict) -> str:
    """'How much did October 2026 cost you?' / 'How much did Coffee cost you in October 2026?'"""
    label = target.get("month_label", "this month")
    if target.get("category"):
        return f"How much did {target['category']} cost you in {label}?"
    return f"How much did {label} cost you?"


def not_offered_text(target: dict) -> str:
    """Plain reason a month isn't playable (never 'you spent $0')."""
    template = NOT_OFFERED_TEXT[target["reason"]]
    amount = format_cents(-target["actual_cents"]) if "actual_cents" in target else ""
    return template.format(label=target.get("month_label", "this month"), amount=amount,
                           category=target.get("category") or "")


def guess_verdict_text(result: dict) -> str:
    """'Close: you were off by $7.00 (18.9%).'  /  'n/a: you were off by $20.00 (n/a).' for a $0 month"""
    return (f"{result['verdict']}: you were off by {format_cents(result['abs_error_cents'])} "
            f"({result['rel_error_text']}).")


def guess_direction_text(result: dict) -> str:
    """'You guessed $30.00 - you underestimated by $7.00.' (README: "$63 underestimation")"""
    guessed = f"You guessed {format_cents(result['guess_cents'])}"
    if result["direction"] == "exact":
        return f"{guessed} - exactly right."
    word = "underestimated" if result["direction"] == "under" else "overestimated"
    return f"{guessed} - you {word} by {format_cents(result['abs_error_cents'])}."


def guess_basis_text(result: dict) -> str:
    """'Based on 3 purchases and 1 refund in October 2026; 2 transfers/income/unknown rows left out.'"""
    parts = [_plural(result.get("purchase_count", 0), "purchase")]
    if result.get("refund_count"):
        parts.append(_plural(result["refund_count"], "refund"))
    where = result.get("month_label", "this month")
    if result.get("category"):
        where = f"{result['category']}, {where}"
    left_out = len(result.get("excluded_ids", []))
    tail = f"; {left_out} transfer/income/unknown {'row' if left_out == 1 else 'rows'} left out" if left_out else ""
    return f"Based on {' and '.join(parts)} in {where}{tail}."
