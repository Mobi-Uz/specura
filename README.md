# Specura

**Specura** is a lightweight, zero-dependency declarative data validation, coercion, and schema inference engine engineered for modern Python 3.12+ applications.

## Features

- **Zero External Dependencies**: Pure Python standard library.
- **Declarative Field Specifications**: Strong typing, value constraints, custom lambdas, regular expressions, and choices.
- **Nested Schemas & List Item Validation**: Validate deeply nested data structures cleanly.
- **Type Coercion**: Gracefully coerce compatible scalar types.
- **Automatic Schema Inference**: Infer structural schemas directly from representative Python dictionary samples.
- **Strict & Flexible Modes**: Enforce exact key matches or permit open extensions.

## Quickstart

```python
from specura import Schema, Field

user_schema = Schema({
    "username": Field(type_=str, required=True, min_len=3),
    "age": Field(type_=int, min_val=18, max_val=120),
    "is_active": Field(type_=bool, default=True),
    "email": Field(type_=str, regex=r"^[\w\.-]+@[\w\.-]+\.\w+$")
})

result = user_schema.validate({
    "username": "alex",
    "age": 28,
    "email": "alex@example.com"
})

if result.is_valid:
    print("Valid Data:", result.cleaned_data)
else:
    print("Errors:", result.errors)
```

## Running Tests

Execute tests with Python's builtin runner:

```bash
python -m unittest discover -v
```
