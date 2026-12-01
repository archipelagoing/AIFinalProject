# compass/ui_contracts.py
#
# Ticket CMP-1114-D2-03 (Gate 2 exit): tool-to-UI contract tests.
#
# WHAT THIS FILE IS
#   Pydantic models for the JSON the UI reads that is NOT a model-tool result:
#     OverviewResult  - compass.overview.build_overview()   (ticket 5, the overview card)
#     XRayTarget(s)   - compass.xray.overview_targets()     (ticket 7, what each amount opens)
#     XRayResult      - compass.xray.build_xray()           (ticket 7, the X-Ray panel)
#     ErrorEnvelope   - the {error, tool, message, details} shape every failure uses (ticket 3)
#   Tool results already have models in compass/tool_contracts.py; together the two files
#   are the single source of truth for every shape the UI consumes.
#
# WHY NEW MODELS INSTEAD OF CHANGING overview.py / xray.py
#   Those modules return plain dicts and stay untouched. These models DESCRIBE the dicts so
#   that (1) a JSON Schema can be exported and diffed, (2) recorded fixtures can be validated,
#   and (3) a renamed/removed/retyped field fails a test instead of breaking the card at runtime.
#   If Dev 1 later wants overview.py/xray.py to build these models directly, nothing here changes.
#
# RULES (same as tool_contracts.Strict)
#   extra="forbid"  an unexpected key is a contract change -> fails
#   strict=True     no type guessing: 37.0 is not 3700 cents, "5" is not 5
#   no defaults     every field is ALWAYS present (null when empty), so the UI sees one shape
#   no float        money is int cents; percentages stay text (PctText in tool_contracts)
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/compass/ui_contracts.py (NEW file, nothing existing is edited)
#   Uses:      compass/tool_contracts.py -> Strict, Cents, Count, ResultId, TransactionId,
#              ExclusionReason, ERROR_CODES; compass/overview.py and compass/xray.py -> their
#              local error codes (read, not changed)
#   Used by:   compass/export_schema.py, compass/record_contracts.py, tests/python/test_contracts.py

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import RootModel

from compass import overview, xray
from compass.periods import PeriodStatus  # noqa: F401  (re-exported for schema readers)
from compass.tool_contracts import (
    ERROR_CODES,
    Cents,
    Count,
    ExclusionReason,
    ResultId,
    Strict,
    TransactionId,
)

# ---------------------------------------------------------------------------
# Error envelope (ticket 3 shape, plus the two local UI codes from tickets 5 and 7)
# ---------------------------------------------------------------------------

# PLACEHOLDER (Dev 1, ticket 7 Q2): the two local reconciliation codes are part of the UI error
# contract until Dev 1 decides their shared names (e.g. one "reconciliation_failed" in ERROR_CODES).
UI_ERROR_CODES = tuple(ERROR_CODES) + (overview.ERROR_RECONCILIATION, xray.ERROR_RECONCILIATION)
# ('invalid_tool_arguments', 'unknown_tool', 'evidence_not_found',
#  'overview_reconciliation_failed', 'xray_reconciliation_failed')
# Built from the constants, so a renamed code in overview.py/xray.py shows up as a schema diff.

ErrorCode = Literal[UI_ERROR_CODES]  # type: ignore[valid-type]


class ErrorDetail(Strict):
    """One problem inside an error: where (loc), what (msg), what was sent (input)."""

    loc: list[str | int]
    msg: str
    input: Any
    # Whatever the caller sent (any JSON value, or null). Shown to developers, not parsed by UI.


class ErrorEnvelope(Strict):
    """{"error": "evidence_not_found", "tool": "explain_total", "message": "...", "details": [...]}"""

    error: ErrorCode
    tool: str | None
    message: str
    details: list[ErrorDetail]


# ---------------------------------------------------------------------------
# Shared pieces
# ---------------------------------------------------------------------------

class Period(Strict):
    """A half-open month [start, end) as the UI receives it (ISO text in JSON)."""

    start: date
    end: date


class LabeledPeriod(Period):
    label: str                      # "October 2026"


class UICoverage(Strict):
    """overview._coverage(): what the card/panel says about how complete the data is."""

    status: Literal["complete", "partial", "unknown"]
    text: str                       # "Oct 1 - Oct 31, 2026"
    covered_first_day: date | None  # null when status is "unknown"
    covered_last_day: date | None
    accounts: list[str]


class ExclusionRef(Strict):
    """{"transaction_id": "T5", "reason": "transfer"}"""

    transaction_id: TransactionId
    reason: ExclusionReason


# ---------------------------------------------------------------------------
# Overview card (ticket 5)
# ---------------------------------------------------------------------------

class OverviewExcluded(ExclusionRef):
    amount_cents: Cents | None
    # The row's own signed amount. null only if the month has > 500 rows and it wasn't listed.


class CashFlowBlock(Strict):
    result_id: ResultId
    income_cents: Cents
    spending_cents: Cents
    net_cents: Cents
    income_count: Count
    excluded: list[ExclusionRef]


class _OverviewLine(Strict):
    spending_cents: Cents
    count: Count
    expense_count: Count
    refund_count: Count
    average_expense_cents: Cents | None
    evidence_ids: list[TransactionId]
    result_id: ResultId | None
    # null only when the name is longer than the tools accept (no drilldown, never a guess).


class MerchantLine(_OverviewLine):
    merchant: str


class CategoryLine(_OverviewLine):
    category: str


# PLACEHOLDER (Dev 1, ticket 5 review): field names frozen as ticket 5 returns them today.
class OverviewResult(Strict):
    """compass.overview.build_overview(con, "2026-10")."""

    state: Literal["ready", "empty"]
    month: str
    period: LabeledPeriod
    result_id: ResultId
    spending_cents: Cents
    spending_label: str
    gross_expense_cents: Cents
    refunds_cents: Cents
    expense_count: Count
    refund_count: Count
    average_expense_cents: Cents | None
    evidence_ids: list[TransactionId]
    cash_flow: CashFlowBlock
    coverage: UICoverage
    excluded: list[OverviewExcluded]
    excluded_text: str
    merchants: list[MerchantLine]
    merchants_truncated: bool
    categories: list[CategoryLine]
    categories_truncated: bool
    transactions_truncated: bool


# ---------------------------------------------------------------------------
# X-Ray (ticket 7)
# ---------------------------------------------------------------------------

Measure = Literal["spending", "net"]


class XRayTarget(Strict):
    """One displayed amount and what is needed to open its X-Ray (xray._target)."""

    key: str                        # "spending", "net_cash_flow", "merchant:Amazon", "compare:a"
    label: str
    result_id: ResultId | None
    headline_cents: Cents | None
    measure: Measure
    scope: dict[Literal["category", "merchant"], str]
    period: Period


class XRayTargets(RootModel[list[XRayTarget]]):
    """compass.xray.overview_targets(data): every amount on the card, in display order."""

    model_config = {"strict": True}


class XRayRow(Strict):
    id: TransactionId
    date: date
    description: str
    merchant: str
    category: str
    category_text: str              # "Gifts (changed by you)" when corrected
    type: Literal["expense", "refund", "income"]
    amount_cents: Cents             # raw signed bank cents
    display_cents: Cents            # in the headline's terms (spending positive)
    display_text: str
    corrected: bool


class XRayExcludedRow(Strict):
    id: TransactionId
    date: date
    description: str
    merchant: str
    amount_cents: Cents
    amount_text: str
    reason: ExclusionReason
    reason_text: str
    corrected: bool


class XRayPage(Strict):
    page: int
    page_size: int
    pages: int


class Reconciliation(Strict):
    sum_included_cents: Cents
    headline_cents: Cents
    matches: bool
    text: str


class ChangedRow(Strict):
    id: TransactionId
    why: str


# PLACEHOLDER (Dev 1, ticket 7 Q1-Q3/Q7): fields frozen as ticket 7's draft returns them today
# (stale/changed_rows come from the evidence-vs-rows stale check, not a stored data_version).
# Any rename Dev 1 asks for: edit here, then `python scripts/check_contracts.py --fix`.
class XRayResult(Strict):
    """compass.xray.build_xray(con, target). state decides which blocks are filled:

        ready    included/excluded/coverage/reconciliation filled, error null
        no_data  everything empty/null (missing period, covered $0, no result_id)
        stale    stale true, changed_rows filled, no rows
        error    error envelope filled, no rows
    """

    state: Literal["ready", "no_data", "stale", "error"]
    key: str | None
    label: str
    result_id: ResultId | None
    measure: Measure
    headline_cents: Cents | None
    headline_text: str
    included: list[XRayRow]
    included_count: Count
    page: XRayPage
    excluded: list[XRayExcludedRow]
    excluded_count: Count
    excluded_text: str
    coverage: UICoverage | None
    reconciliation: Reconciliation | None
    stale: bool
    changed_rows: list[ChangedRow]
    error: ErrorEnvelope | None
