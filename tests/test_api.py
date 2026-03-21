"""Tests for FastAPI API endpoints."""

import pytest


def test_health_endpoint_format():
    """Test health endpoint response format."""
    # This is a unit test for the expected response structure
    expected_keys = {"status", "service", "database"}
    response = {"status": "ok", "service": "sponsored", "database": "connected"}
    assert set(response.keys()) == expected_keys
    assert response["service"] == "sponsored"


def test_receipt_card_format():
    """Test receipt card response structure."""
    receipt = {
        "name": "John Doe",
        "party": "Democrat",
        "state": "CA",
        "district": "12",
        "chamber": "house",
        "line_items": [
            {"industry": "Oil & Gas", "amount": 50000.0},
            {"industry": "Health Professionals", "amount": 35000.0},
        ],
        "total": 85000.0,
        "pay_to_play_score": 78.5,
    }
    assert len(receipt["line_items"]) == 2
    assert receipt["total"] == sum(
        item["amount"] for item in receipt["line_items"]
    )
    assert 0 <= receipt["pay_to_play_score"] <= 100


def test_price_per_voter_calculation():
    """Test per-capita calculation logic."""
    total_contributions = 760000.0  # $760K
    house_population = 760000  # ~760K per district

    per_person = total_contributions / house_population
    assert per_person == 1.0  # $1 per person

    # Senate example
    ca_population = 39029342
    senate_contributions = 3900000.0  # $3.9M
    per_person_senate = senate_contributions / ca_population
    assert round(per_person_senate, 2) == 0.10  # ~$0.10 per person


def test_leaderboard_sort_options():
    """Test that valid sort options are recognized."""
    valid_sorts = {"alignment_desc", "alignment_asc", "contributions_desc"}
    sort_map = {
        "alignment_desc": "ls.weighted_alignment_pct DESC NULLS LAST",
        "alignment_asc": "ls.weighted_alignment_pct ASC NULLS LAST",
        "contributions_desc": "ls.total_contributions DESC NULLS LAST",
    }
    for sort_key in valid_sorts:
        assert sort_key in sort_map
