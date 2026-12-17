from types import SimpleNamespace

from compass.contracts import TransactionType
from compass.questions import Request, grounded_follow_up_suggestions


def _transactions():
    return [
        SimpleNamespace(posted_date="2026-05-03", effective_type=TransactionType.EXPENSE,
                        effective_category="Groceries"),
        SimpleNamespace(posted_date="2026-05-04", effective_type=TransactionType.INCOME,
                        effective_category="Income"),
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
