from types import SimpleNamespace

import pytest

from compass.wrapped_slm import CARD_KEYS, card_metadata


def summary():
    rows = (SimpleNamespace(id="row-1", posted_date="2026-05-01"),
            SimpleNamespace(id="row-2", posted_date="2026-05-02"))
    return SimpleNamespace(rows=rows, excluded_rows=(), income_rows=(rows[0],), expense_rows=(rows[1],))


def test_all_wrapped_cards_use_structured_metadata_and_evidence_ids():
    for card in CARD_KEYS:
        metadata = card_metadata(card, summary())
        assert "rows" not in metadata and "transactions" not in metadata
        assert metadata["evidence_ids"] == ("row-1", "row-2")
        assert isinstance(metadata["metrics"], dict)


def test_unknown_wrapped_card_is_rejected():
    with pytest.raises(ValueError, match="Unsupported"):
        card_metadata("unknown", summary())
