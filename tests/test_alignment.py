"""Tests for Pay to Play alignment calculator."""

from decimal import Decimal

from etl.alignment import _ALIGNMENT_MAP, _confidence_level, _safe_pct


def test_confidence_low():
    """Test low confidence for few votes."""
    assert _confidence_level(0) == "low"
    assert _confidence_level(3) == "low"
    assert _confidence_level(4) == "low"


def test_confidence_medium():
    """Test medium confidence."""
    assert _confidence_level(5) == "medium"
    assert _confidence_level(10) == "medium"
    assert _confidence_level(20) == "medium"


def test_confidence_high():
    """Test high confidence for many votes."""
    assert _confidence_level(21) == "high"
    assert _confidence_level(100) == "high"


def test_safe_pct_perfect():
    """Test 100% alignment."""
    result = _safe_pct(10, 10)
    assert float(result) == 100.0


def test_safe_pct_zero():
    """Test 0% alignment."""
    result = _safe_pct(0, 10)
    assert float(result) == 0.0


def test_safe_pct_partial():
    """Test partial alignment."""
    result = _safe_pct(7, 10)
    assert float(result) == 70.0


def test_safe_pct_no_votes():
    """Test with zero denominator."""
    result = _safe_pct(0, 0)
    assert float(result) == 0.0


def test_alignment_map_support_yea():
    """Industry supports bill, legislator votes Yea -> aligned."""
    assert _ALIGNMENT_MAP[("support", "Yea")] is True


def test_alignment_map_support_nay():
    """Industry supports bill, legislator votes Nay -> not aligned."""
    assert _ALIGNMENT_MAP[("support", "Nay")] is False


def test_alignment_map_oppose_nay():
    """Industry opposes bill, legislator votes Nay -> aligned."""
    assert _ALIGNMENT_MAP[("oppose", "Nay")] is True


def test_alignment_map_oppose_yea():
    """Industry opposes bill, legislator votes Yea -> not aligned."""
    assert _ALIGNMENT_MAP[("oppose", "Yea")] is False


def test_alignment_map_coverage():
    """All four combinations are covered."""
    assert len(_ALIGNMENT_MAP) == 4
    expected_keys = {
        ("support", "Yea"),
        ("support", "Nay"),
        ("oppose", "Yea"),
        ("oppose", "Nay"),
    }
    assert set(_ALIGNMENT_MAP.keys()) == expected_keys


def test_safe_pct_returns_decimal():
    """Result should be a Decimal."""
    result = _safe_pct(5, 10)
    assert isinstance(result, Decimal)
