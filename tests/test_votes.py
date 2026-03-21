"""Tests for Congress votes sync module."""

import pytest

from etl.congress_votes import _make_bill_id, _parse_date


def test_make_bill_id():
    """Test bill ID construction."""
    assert _make_bill_id("hr", 1234, 119) == "hr1234-119"
    assert _make_bill_id("s", 42, 118) == "s42-118"
    assert _make_bill_id("hjres", 100, 119) == "hjres100-119"


def test_make_bill_id_uppercase():
    """Test bill ID with uppercase input."""
    assert _make_bill_id("HR", 1234, 119) == "hr1234-119"


def test_parse_date_iso():
    """Test parsing ISO date."""
    result = _parse_date("2025-03-01")
    assert result is not None
    assert result.year == 2025
    assert result.month == 3


def test_parse_date_with_time():
    """Test parsing ISO datetime."""
    result = _parse_date("2025-03-01T00:00:00Z")
    assert result is not None
    assert result.year == 2025


def test_parse_date_none():
    """Test None input."""
    assert _parse_date(None) is None


def test_parse_date_empty():
    """Test empty string."""
    assert _parse_date("") is None


def test_bill_id_format():
    """Test bill_id format consistency."""
    bill_id = _make_bill_id("hr", 1, 119)
    parts = bill_id.split("-")
    assert len(parts) == 2
    assert parts[1] == "119"
    assert parts[0].startswith("hr")
