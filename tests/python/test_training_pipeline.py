import pytest

from training.pipeline import DATASET_SCHEMA_VERSION, generate_examples, quality_report, split_examples, validate_example


def test_gate2_training_pipeline_generates_500_synthetic_examples():
    rows = generate_examples(500)
    assert len(rows) == 500
    assert {row["schema_version"] for row in rows} == {DATASET_SCHEMA_VERSION}
    assert {row["source"] for row in rows} == {"synthetic-template"}
    assert {row["assistant"]["intent"] for row in rows} == {
        "get_income", "get_expenses", "get_category_spending", "get_largest_expenses", "get_surplus"
    }
    assert {row["assistant"]["tone"] for row in rows} >= {"gentle", "direct", "neutral", "supportive"}
    assert {row["assistant"]["uncertain"] for row in rows} == {True, False}
    for row in rows:
        validate_example(row)


def test_training_validation_rejects_mismatched_trace_and_non_synthetic_source():
    row = generate_examples(1)[0]
    row["source"] = "real-user"
    with pytest.raises(ValueError):
        validate_example(row)
    row = generate_examples(1)[0]
    row["assistant"]["tool_trace"]["tool"] = "get_surplus"
    with pytest.raises(ValueError):
        validate_example(row)


def test_training_split_is_deterministic_and_has_no_cross_split_duplicates():
    examples = generate_examples(500)
    first = split_examples(examples)
    second = split_examples(examples)
    assert {key: [row["id"] for row in value] for key, value in first.items()} == {key: [row["id"] for row in value] for key, value in second.items()}
    assert {key: len(value) for key, value in first.items()} == {"train": 400, "validation": 50, "test": 50}
    report = quality_report(first)
    assert report["passed"] is True
    assert report["leakage_errors"] == []
    assert report["unique_ids"] == report["total"] == 500
    assert report["unique_questions"] == 500
    assert report["semantic_near_duplicate_warnings"]
