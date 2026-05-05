import pytest

from app.schemas.dataset import ExpectedSchemaColumn
from app.services.schema_alignment import (
    SchemaCompareResult,
    compare_expected_to_uploaded,
    normalize_dtype,
)


@pytest.mark.parametrize(
    ("inp", "expected"),
    [
        ("int64", "integer"),
        ("Int64", "integer"),
        ("float64", "float"),
        ("bool", "boolean"),
        ("object", "text"),
        ("string", "text"),
        ("datetime64[ns]", "datetime"),
    ],
)
def test_normalize_dtype(inp, expected):
    assert normalize_dtype(inp) == expected


def test_compare_perfect_match_object_columns():
    uploaded = [
        {"name": "a", "dtype": "object", "nullable": False},
        {"name": "b", "dtype": "int64", "nullable": False},
    ]
    expected = [
        ExpectedSchemaColumn(name="a"),
        ExpectedSchemaColumn(name="b", dtype="int64", nullable=False),
    ]
    r: SchemaCompareResult = compare_expected_to_uploaded(expected, uploaded)
    assert r.aligned
    assert not r.missing_columns
    assert not r.extra_columns
    assert "matches" in r.messages[0].lower()


def test_compare_missing_extra_and_dtype():
    uploaded = [{"name": "x", "dtype": "float64", "nullable": True}]
    expected = [
        ExpectedSchemaColumn(name="y"),
        ExpectedSchemaColumn(name="x", dtype="int64"),
    ]
    r = compare_expected_to_uploaded(expected, uploaded)
    assert not r.aligned
    assert "y" in r.missing_columns
    assert any("dtype" in m.lower() or "type mismatch" in m.lower() for m in r.messages)


def test_duplicate_expected_names_flagged():
    uploaded = [{"name": "a", "dtype": "object", "nullable": False}]
    expected = [
        ExpectedSchemaColumn(name="a"),
        ExpectedSchemaColumn(name="a"),
    ]
    r = compare_expected_to_uploaded(expected, uploaded)
    assert not r.aligned
    assert "a" in r.duplicate_expected_names
