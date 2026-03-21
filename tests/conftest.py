"""Test fixtures for SPONSORED."""

import asyncio
import os

import pytest

# Set test env vars before any app imports
os.environ["DATABASE_URL"] = (
    "postgresql://sponsored:sponsored_pwd_change_me@localhost:5433/sponsored_test"
)
os.environ["FEC_API_KEY"] = "DEMO_KEY"
os.environ["CONGRESS_API_KEY"] = "DEMO_KEY"
os.environ["DATA_DIR"] = "/tmp/sponsored-test"
os.environ["LOG_LEVEL"] = "WARNING"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for session-scoped async fixtures."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_legislator():
    """Sample legislator data for testing."""
    return {
        "bioguide_id": "T000001",
        "opensecrets_id": "N00000001",
        "fec_ids": ["H8TX22001"],
        "govtrack_id": 400001,
        "votesmart_id": 1001,
        "first_name": "Test",
        "last_name": "Legislator",
        "party": "Democrat",
        "state": "TX",
        "district": "22",
        "chamber": "house",
        "in_office": True,
        "photo_url": None,
        "birthday": "1965-01-15",
        "gender": "M",
        "wikipedia_id": "Test_Legislator",
        "ballotpedia_id": "Test Legislator",
    }


@pytest.fixture
def sample_legislators_yaml():
    """Sample congress-legislators YAML data."""
    return [
        {
            "id": {
                "bioguide": "A000055",
                "opensecrets": "N00003028",
                "fec": ["H6AL04098"],
                "govtrack": 400004,
                "votesmart": 441,
                "wikipedia": "Robert_Aderholt",
                "ballotpedia": "Robert_Aderholt",
            },
            "name": {"first": "Robert", "last": "Aderholt"},
            "bio": {"birthday": "1965-07-22", "gender": "M"},
            "terms": [
                {
                    "type": "rep",
                    "start": "2023-01-03",
                    "end": "2025-01-03",
                    "state": "AL",
                    "district": 4,
                    "party": "Republican",
                }
            ],
        },
        {
            "id": {
                "bioguide": "B001230",
                "opensecrets": "N00004367",
                "fec": ["S8WI00156", "H0WI02070"],
                "govtrack": 400013,
                "votesmart": 3470,
                "wikipedia": "Tammy_Baldwin",
                "ballotpedia": "Tammy Baldwin",
            },
            "name": {"first": "Tammy", "last": "Baldwin"},
            "bio": {"birthday": "1962-02-11", "gender": "F"},
            "terms": [
                {
                    "type": "sen",
                    "start": "2019-01-03",
                    "end": "2025-01-03",
                    "state": "WI",
                    "party": "Democrat",
                    "state_rank": "junior",
                }
            ],
        },
    ]


@pytest.fixture
def sample_fec_response():
    """Sample OpenFEC API response."""
    return {
        "api_version": "1.0",
        "pagination": {
            "count": 2,
            "page": 1,
            "pages": 1,
            "per_page": 20,
            "last_indexes": None,
        },
        "results": [
            {
                "contributor_name": "SMITH, JOHN",
                "contributor_employer": "EXXONMOBIL",
                "contributor_occupation": "EXECUTIVE",
                "contribution_receipt_amount": 2800.0,
                "contribution_receipt_date": "2024-03-15",
                "committee_id": "C00123456",
                "candidate_id": "H8TX22001",
                "two_year_transaction_period": 2024,
                "memo_text": None,
                "is_individual": True,
                "entity_type": "IND",
                "contributor_state": "TX",
                "contributor_zip": "77001",
                "sub_id": "4030220241234567890",
            },
            {
                "contributor_name": "ENERGY PAC",
                "contributor_employer": None,
                "contributor_occupation": None,
                "contribution_receipt_amount": 5000.0,
                "contribution_receipt_date": "2024-05-01",
                "committee_id": "C00654321",
                "candidate_id": "H8TX22001",
                "two_year_transaction_period": 2024,
                "memo_text": None,
                "is_individual": False,
                "entity_type": "COM",
                "contributor_state": "DC",
                "contributor_zip": "20001",
                "sub_id": "4030220241234567891",
            },
        ],
    }


@pytest.fixture
def sample_crp_categories():
    """Sample CRP Categories data."""
    return """Catcode|Catname|Catorder|Industry|Sector|SectorLong
E1100|Alternative Energy Production & Services|E11|E11|E|Energy & Natural Resources
E1300|Oil & Gas|E01|E01|E|Energy & Natural Resources
H1000|Health Professionals|H01|H01|H|Health
H1100|Hospitals & Nursing Homes|H02|H02|H|Health
F2100|Commercial Banks|F03|F03|F|Finance, Insurance & Real Estate
D1000|Defense Aerospace|D01|D01|D|Defense
"""


@pytest.fixture
def sample_bill():
    """Sample bill data."""
    return {
        "bill_id": "hr1234-119",
        "congress": 119,
        "bill_type": "hr",
        "number": 1234,
        "title": "Clean Energy Innovation Act",
        "short_title": "CEIA",
        "subjects": ["Energy", "Environmental protection"],
        "policy_area": "Energy",
        "latest_action": "Referred to committee",
        "latest_action_date": "2025-03-01",
        "sponsor_bioguide_id": "A000055",
        "introduced_date": "2025-02-15",
    }


@pytest.fixture
def sample_vote():
    """Sample roll call vote data."""
    return {
        "vote_id": "h123-119.2025",
        "bill_id": "hr1234-119",
        "chamber": "house",
        "congress": 119,
        "session": "2025",
        "vote_number": 123,
        "date": "2025-04-15",
        "question": "On Passage",
        "result": "Passed",
        "yes_count": 250,
        "no_count": 180,
        "not_voting_count": 5,
        "description": "On Passage of HR 1234",
    }
