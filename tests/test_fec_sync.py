"""Tests for OpenFEC API sync module."""

import pytest

from etl.fec_sync import _classify_contribution, _safe_decimal, _safe_date


def test_classify_individual():
    """Test individual contribution classification."""
    record = {"entity_type": "IND", "is_individual": True}
    assert _classify_contribution(record) == "individual"


def test_classify_pac():
    """Test PAC contribution classification."""
    record = {"entity_type": "COM", "is_individual": False}
    assert _classify_contribution(record) == "pac"


def test_classify_party():
    """Test party contribution classification."""
    record = {"entity_type": "PTY", "is_individual": False}
    assert _classify_contribution(record) == "party"


def test_classify_other():
    """Test other contribution classification."""
    record = {"entity_type": "ORG", "is_individual": False}
    assert _classify_contribution(record) == "other"


def test_classify_individual_overrides_entity_type():
    """is_individual=True always returns 'individual'."""
    record = {"entity_type": "COM", "is_individual": True}
    assert _classify_contribution(record) == "individual"


def test_classify_missing_entity_type():
    """Missing entity_type with is_individual=False -> 'other'."""
    record = {"is_individual": False}
    assert _classify_contribution(record) == "other"


def test_classify_none_entity_type():
    """None entity_type with is_individual=True -> 'individual'."""
    record = {"entity_type": None, "is_individual": True}
    assert _classify_contribution(record) == "individual"


def test_safe_decimal_normal():
    assert _safe_decimal(2800.0) is not None
    assert float(_safe_decimal(2800.0)) == 2800.0


def test_safe_decimal_string():
    assert float(_safe_decimal("1234.56")) == 1234.56


def test_safe_decimal_none():
    assert _safe_decimal(None) is None


def test_safe_decimal_invalid():
    assert _safe_decimal("not_a_number") is None


def test_safe_date_normal():
    result = _safe_date("2024-03-15")
    assert result is not None
    assert result.year == 2024
    assert result.month == 3
    assert result.day == 15


def test_safe_date_with_time():
    result = _safe_date("2024-03-15T12:00:00")
    assert result is not None
    assert result.year == 2024


def test_safe_date_none():
    assert _safe_date(None) is None


def test_safe_date_empty():
    assert _safe_date("") is None


def test_safe_date_invalid():
    assert _safe_date("not-a-date") is None
