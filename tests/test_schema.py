"""Tests for Specura schema validation module."""

import unittest
from specura.schema import Schema, Field, ValidationError


class TestSchemaValidation(unittest.TestCase):

    def test_basic_valid_data(self):
        schema = Schema({
            "name": Field(type_=str, required=True),
            "age": Field(type_=int, min_val=0, max_val=150),
            "is_active": Field(type_=bool, default=True),
            "email": Field(type_=str, regex=r"^[\w\.-]+@[\w\.-]+\.\w+$")
        })
        data = {
            "name": "Alice",
            "age": 30,
            "email": "alice@example.com"
        }
        result = schema.validate(data)
        self.assertTrue(result.is_valid)
        self.assertEqual(result.cleaned_data["name"], "Alice")
        self.assertEqual(result.cleaned_data["age"], 30)
        self.assertTrue(result.cleaned_data["is_active"])
        self.assertEqual(result.cleaned_data["email"], "alice@example.com")

    def test_missing_required_field(self):
        schema = Schema({
            "name": Field(type_=str, required=True)
        })
        result = schema.validate({})
        self.assertFalse(result.is_valid)
        self.assertIn("name", result.errors)

    def test_coercion_and_choices(self):
        schema = Schema({
            "count": Field(type_=int, coerce=True),
            "status": Field(type_=str, choices=["pending", "approved", "rejected"])
        })
        res = schema.validate({"count": "42", "status": "approved"})
        self.assertTrue(res.is_valid)
        self.assertEqual(res.cleaned_data["count"], 42)

        res_bad = schema.validate({"count": "42", "status": "unknown"})
        self.assertFalse(res_bad.is_valid)
        self.assertIn("status", res_bad.errors)

    def test_custom_validator(self):
        schema = Schema({
            "even_num": Field(type_=int, custom=lambda x: x % 2 == 0)
        })
        res_ok = schema.validate({"even_num": 4})
        self.assertTrue(res_ok.is_valid)

        res_err = schema.validate({"even_num": 5})
        self.assertFalse(res_err.is_valid)
        self.assertIn("even_num", res_err.errors)

    def test_nested_schema_and_list_item(self):
        address_schema = Schema({
            "city": Field(type_=str, required=True),
            "zip_code": Field(type_=str, required=True)
        })
        user_schema = Schema({
            "address": Field(type_=dict, nested_schema=address_schema),
            "scores": Field(type_=list, item_field=Field(type_=int, min_val=0))
        })
        data = {
            "address": {"city": "Metropolis", "zip_code": "10001"},
            "scores": [95, 88, 100]
        }
        res = user_schema.validate(data)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.cleaned_data["address"]["city"], "Metropolis")
        self.assertEqual(res.cleaned_data["scores"], [95, 88, 100])

    def test_strict_mode(self):
        schema = Schema({
            "id": Field(type_=int)
        }, strict=True)
        res = schema.validate({"id": 1, "extra": "unwanted"})
        self.assertFalse(res.is_valid)
        self.assertIn("_unknown", res.errors)

    def test_validate_or_raise(self):
        schema = Schema({"key": Field(type_=str, required=True)})
        with self.assertRaises(ValidationError):
            schema.validate_or_raise({})

        cleaned = schema.validate_or_raise({"key": "value"})
        self.assertEqual(cleaned["key"], "value")
