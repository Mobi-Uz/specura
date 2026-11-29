"""Specura - Declarative Data Validation and Coercion Engine."""

from specura.schema import Field, Schema, ValidationResult, ValidationError
from specura.validator import infer_schema

__version__ = "0.1.0"
__all__ = [
    "Field",
    "Schema",
    "ValidationResult",
    "ValidationError",
    "infer_schema",
]
