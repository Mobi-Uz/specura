"""Tests for Specura validator inference module."""

import unittest
from specura.validator import infer_schema


class TestSchemaInfer(unittest.TestCase):

    def test_infer_schema_and_validate(self):
        sample = {
            "title": "Document",
            "views": 100,
            "published": True,
            "tags": ["python", "dev"],
            "meta": {"author": "Dev"}
        }
        schema = infer_schema(sample)
        res = schema.validate(sample)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.cleaned_data["title"], "Document")
        self.assertTrue(res.cleaned_data["published"])
        self.assertEqual(res.cleaned_data["views"], 100)
        self.assertEqual(res.cleaned_data["tags"], ["python", "dev"])
        self.assertEqual(res.cleaned_data["meta"]["author"], "Dev")

    def test_infer_schema_mismatch(self):
        sample = {"count": 10}
        schema = infer_schema(sample)
        res = schema.validate({"count": "not an int"})
        self.assertFalse(res.is_valid)
        self.assertIn("count", res.errors)
