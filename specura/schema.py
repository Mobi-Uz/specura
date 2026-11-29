"""Schema definition and Field specs for Specura."""

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union


class ValidationError(Exception):
    """Raised when data validation fails during strict assertion."""

    def __init__(self, errors: Dict[str, List[str]]):
        self.errors = errors
        super().__init__(f"Validation failed with {len(errors)} field error(s): {errors}")


@dataclass
class ValidationResult:
    """Encapsulates outcome of a schema validation."""

    is_valid: bool
    cleaned_data: Dict[str, Any] = field(default_factory=dict)
    errors: Dict[str, List[str]] = field(default_factory=dict)


class Field:
    """Defines validation rules and coercion behavior for a single payload property."""

    def __init__(
        self,
        type_: Union[type, Tuple[type, ...]] = str,
        *,
        required: bool = True,
        default: Any = None,
        choices: Optional[Sequence[Any]] = None,
        min_val: Optional[Union[int, float]] = None,
        max_val: Optional[Union[int, float]] = None,
        min_len: Optional[int] = None,
        max_len: Optional[int] = None,
        regex: Optional[str] = None,
        custom: Optional[Callable[[Any], bool]] = None,
        nested_schema: Optional["Schema"] = None,
        item_field: Optional["Field"] = None,
        coerce: bool = False,
    ):
        self.type_ = type_
        self.required = required
        self.default = default
        self.choices = set(choices) if choices is not None else None
        self.min_val = min_val
        self.max_val = max_val
        self.min_len = min_len
        self.max_len = max_len
        self.regex = re.compile(regex) if regex else None
        self.custom = custom
        self.nested_schema = nested_schema
        self.item_field = item_field
        self.coerce = coerce


class Schema:
    """Schema container used to validate dynamic dictionary structures."""

    def __init__(self, fields: Dict[str, Field], *, strict: bool = False):
        self.fields = fields
        self.strict = strict

    def validate(self, data: Dict[str, Any]) -> ValidationResult:
        """Validate input dictionary against configured field rules."""
        if not isinstance(data, dict):
            return ValidationResult(
                is_valid=False,
                cleaned_data={},
                errors={"_root": [f"Expected dictionary input, got {type(data).__name__}"]},
            )

        cleaned: Dict[str, Any] = {}
        errors: Dict[str, List[str]] = {}

        if self.strict:
            unknown_keys = set(data.keys()) - set(self.fields.keys())
            if unknown_keys:
                errors["_unknown"] = [f"Unexpected key(s) in strict mode: {', '.join(sorted(unknown_keys))}"]

        for key, field_spec in self.fields.items():
            field_errors: List[str] = []

            if key not in data or data[key] is None:
                if field_spec.required and field_spec.default is None:
                    field_errors.append("Field is required.")
                    errors[key] = field_errors
                    continue
                elif field_spec.default is not None:
                    cleaned[key] = field_spec.default() if callable(field_spec.default) else field_spec.default
                    continue
                else:
                    cleaned[key] = None
                    continue

            val = data[key]

            if field_spec.coerce and not isinstance(val, field_spec.type_):
                try:
                    target_type = field_spec.type_[0] if isinstance(field_spec.type_, tuple) else field_spec.type_
                    if target_type is bool and isinstance(val, str):
                        val = val.lower() in ("true", "1", "yes")
                    else:
                        val = target_type(val)
                except (ValueError, TypeError):
                    field_errors.append(f"Value '{val}' could not be coerced to {field_spec.type_}.")
                    errors[key] = field_errors
                    continue

            expected_types = field_spec.type_ if isinstance(field_spec.type_, tuple) else (field_spec.type_,)
            if isinstance(val, bool) and int in expected_types and bool not in expected_types:
                field_errors.append(f"Expected type {field_spec.type_}, got bool.")
            elif not isinstance(val, expected_types):
                field_errors.append(f"Expected type {field_spec.type_}, got {type(val).__name__}.")

            if field_errors:
                errors[key] = field_errors
                continue

            if field_spec.choices is not None and val not in field_spec.choices:
                field_errors.append(f"Value '{val}' not in allowed choices {sorted(list(field_spec.choices))}.")

            if field_spec.min_val is not None and isinstance(val, (int, float)):
                if val < field_spec.min_val:
                    field_errors.append(f"Value {val} is below minimum {field_spec.min_val}.")

            if field_spec.max_val is not None and isinstance(val, (int, float)):
                if val > field_spec.max_val:
                    field_errors.append(f"Value {val} exceeds maximum {field_spec.max_val}.")

            if field_spec.min_len is not None and hasattr(val, "__len__"):
                if len(val) < field_spec.min_len:
                    field_errors.append(f"Length {len(val)} is below minimum length {field_spec.min_len}.")

            if field_spec.max_len is not None and hasattr(val, "__len__"):
                if len(val) > field_spec.max_len:
                    field_errors.append(f"Length {len(val)} exceeds maximum length {field_spec.max_len}.")

            if field_spec.regex is not None and isinstance(val, str):
                if not field_spec.regex.search(val):
                    field_errors.append(f"Value '{val}' does not match required regex pattern.")

            if field_spec.custom is not None:
                try:
                    if field_spec.custom(val) is False:
                        field_errors.append("Custom validator returned False.")
                except Exception as ex:
                    field_errors.append(f"Custom validator error: {ex}")

            if field_spec.nested_schema is not None and isinstance(val, dict):
                nested_res = field_spec.nested_schema.validate(val)
                if not nested_res.is_valid:
                    for n_key, n_errs in nested_res.errors.items():
                        field_errors.extend([f"[{n_key}]: {e}" for e in n_errs])
                else:
                    val = nested_res.cleaned_data

            if field_spec.item_field is not None and isinstance(val, (list, tuple)):
                cleaned_items = []
                item_schema = Schema({"item": field_spec.item_field})
                for idx, item in enumerate(val):
                    res_item = item_schema.validate({"item": item})
                    if not res_item.is_valid:
                        for err in res_item.errors.get("item", []):
                            field_errors.append(f"Item at index {idx}: {err}")
                    else:
                        cleaned_items.append(res_item.cleaned_data["item"])
                val = type(val)(cleaned_items)

            if field_errors:
                errors[key] = field_errors
            else:
                cleaned[key] = val

        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, cleaned_data=cleaned, errors=errors)

    def validate_or_raise(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate data and return cleaned dictionary or raise ValidationError."""
        result = self.validate(data)
        if not result.is_valid:
            raise ValidationError(result.errors)
        return result.cleaned_data
