"""Synthetic, schema-checked training-data utilities for Compass."""

from .pipeline import DATASET_SCHEMA_VERSION, generate_examples, validate_example

__all__ = ["DATASET_SCHEMA_VERSION", "generate_examples", "validate_example"]
