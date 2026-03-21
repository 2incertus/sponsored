"""Tests for identity resolver ETL module."""

import pytest

# Import will be available after the agent writes the module
# For now test the parsing logic


def test_parse_legislator_current(sample_legislators_yaml):
    """Test parsing a current legislator record."""
    from etl.identity import parse_legislator

    record = sample_legislators_yaml[0]
    result = parse_legislator(record, is_current=True)

    assert result["bioguide_id"] == "A000055"
    assert result["opensecrets_id"] == "N00003028"
    assert result["fec_ids"] == ["H6AL04098"]
    assert result["govtrack_id"] == 400004
    assert result["votesmart_id"] == 441
    assert result["first_name"] == "Robert"
    assert result["last_name"] == "Aderholt"
    assert result["party"] == "Republican"
    assert result["state"] == "AL"
    assert result["district"] == "4"
    assert result["chamber"] == "house"
    assert result["in_office"] is True
    assert result["gender"] == "M"
    assert result["wikipedia_id"] == "Robert_Aderholt"


def test_parse_legislator_senator(sample_legislators_yaml):
    """Test parsing a senator record."""
    from etl.identity import parse_legislator

    record = sample_legislators_yaml[1]
    result = parse_legislator(record, is_current=True)

    assert result["bioguide_id"] == "B001230"
    assert result["chamber"] == "senate"
    assert result["district"] is None  # Senators don't have districts
    assert result["fec_ids"] == ["S8WI00156", "H0WI02070"]


def test_parse_legislator_historical(sample_legislators_yaml):
    """Test parsing a historical (not in office) legislator."""
    from etl.identity import parse_legislator

    record = sample_legislators_yaml[0]
    result = parse_legislator(record, is_current=False)

    assert result["in_office"] is False


def test_parse_legislator_missing_fields():
    """Test parsing a record with missing optional fields."""
    from etl.identity import parse_legislator

    record = {
        "id": {
            "bioguide": "X000001",
            "govtrack": 999999,
        },
        "name": {"first": "Unknown", "last": "Person"},
        "bio": {"gender": "M"},
        "terms": [
            {
                "type": "rep",
                "start": "2023-01-03",
                "end": "2025-01-03",
                "state": "CA",
                "district": 1,
                "party": "Independent",
            }
        ],
    }
    result = parse_legislator(record, is_current=True)

    assert result["bioguide_id"] == "X000001"
    assert result["opensecrets_id"] is None
    assert result["fec_ids"] == []
    assert result["votesmart_id"] is None
    assert result["birthday"] is None


def test_parse_legislator_uses_latest_term():
    """Test that the most recent term is used for party/state/district."""
    from etl.identity import parse_legislator

    record = {
        "id": {"bioguide": "M000001", "govtrack": 100001},
        "name": {"first": "Multi", "last": "Term"},
        "bio": {"gender": "F"},
        "terms": [
            {
                "type": "rep",
                "start": "2019-01-03",
                "end": "2021-01-03",
                "state": "NY",
                "district": 5,
                "party": "Democrat",
            },
            {
                "type": "sen",
                "start": "2021-01-03",
                "end": "2027-01-03",
                "state": "NY",
                "party": "Democrat",
            },
        ],
    }
    result = parse_legislator(record, is_current=True)

    assert result["chamber"] == "senate"
    assert result["district"] is None
