from types import SimpleNamespace

from compass.contracts import TransactionType
from compass.questions import Request, grounded_follow_up_suggestions


def _transactions():
    return [
        SimpleNamespace(id="e1", posted_date="2026-05-03", amount_cents=-2500,
                        effective_type=TransactionType.EXPENSE, effective_category="Groceries"),
        SimpleNamespace(id="i1", posted_date="2026-05-04", amount_cents=5000,
                        effective_type=TransactionType.INCOME, effective_category="Income"),
    ]


def test_follow_up_suggestions_are_supported_and_month_scoped():
    suggestions = grounded_follow_up_suggestions(_transactions(), "2026-05")
    assert suggestions
    for _label, request in suggestions:
        assert isinstance(request, Request)
        assert request.month == "2026-05"
        assert request.tool in {
            "get_income", "get_expenses", "get_surplus", "get_category_spending"
        }


def test_follow_up_suggestions_are_empty_for_unavailable_month():
    assert grounded_follow_up_suggestions(_transactions(), "2099-01") == ()


def test_follow_up_suggestions_are_empty_without_imported_rows():
    assert grounded_follow_up_suggestions([], "2026-05") == ()


def test_partial_expense_data_does_not_suggest_income_or_surplus():
    rows = [SimpleNamespace(
        posted_date="2026-05-03",
        amount_cents=-2500,
        id="e1",
        effective_type=TransactionType.EXPENSE,
        effective_category="Groceries",
    )]

    suggestions = grounded_follow_up_suggestions(rows, "2026-05")

    labels = {label for label, _request in suggestions}
    tools = {request.tool for _label, request in suggestions}
    assert labels == {"Review my classified expenses", "Explore Groceries spending"}
    assert tools == {"get_expenses", "get_category_spending"}


def test_income_only_data_does_not_suggest_expenses_or_surplus():
    rows = [SimpleNamespace(
        posted_date="2026-05-03",
        amount_cents=5000,
        id="i1",
        effective_type=TransactionType.INCOME,
        effective_category="Income",
    )]

    suggestions = grounded_follow_up_suggestions(rows, "2026-05")

    assert [(label, request.tool) for label, request in suggestions] == [
        ("Review my classified income", "get_income"),
    ]
