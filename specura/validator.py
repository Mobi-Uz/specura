"""High-level schema inference and builder helpers for Specura."""

from typing import Any, Dict
from specura.schema import Field, Schema


def infer_schema(sample_data: Dict[str, Any], *, strict: bool = False) -> Schema:
    """Infer a structural Schema dynamically from a sample dictionary."""
    fields: Dict[str, Field] = {}
    for key, value in sample_data.items():
        if isinstance(value, bool):
            fields[key] = Field(type_=bool, required=True)
        elif isinstance(value, int):
            fields[key] = Field(type_=int, required=True)
        elif isinstance(value, float):
            fields[key] = Field(type_=float, required=True)
        elif isinstance(value, str):
            fields[key] = Field(type_=str, required=True)
        elif isinstance(value, dict):
            fields[key] = Field(type_=dict, required=True, nested_schema=infer_schema(value, strict=strict))
        elif isinstance(value, list):
            item_field = None
            if len(value) > 0:
                first_type = type(value[0])
                if all(isinstance(x, first_type) for x in value):
                    item_field = Field(type_=first_type, required=True)
            fields[key] = Field(type_=list, required=True, item_field=item_field)
        else:
            fields[key] = Field(type_=type(value), required=True)
    return Schema(fields=fields, strict=strict)
