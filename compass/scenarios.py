"""Exact-cent, pure What If? calculations and conservative historical rent evidence."""

# HOW THIS FILE RELATES TO THE REPO (ticket 10 change)
#   Goes to:   git_repo/compass/scenarios.py (an EDIT, not a new file)
#   Change for CMP-1119-D2-03 (ticket 10): the "fewer purchases" What If is ADDED at the
#   bottom (what_if and its text helpers). The rent scenario above it (ScenarioInputs,
#   identify_rent, calculate_scenario) is not changed, so test_phase4.py behaves as before.

from dataclasses import dataclass
from typing import Literal
import re

from compass.contracts import Transaction, TransactionType, validate_cents
from compass.money import average_cents, format_cents, kind_of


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
