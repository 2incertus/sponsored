"""Tests for industry taxonomy loader."""


def test_parse_crp_line():
    """Test parsing a single CRP category line."""
    from etl.industry import parse_crp_line

    result = parse_crp_line("E1300|Oil & Gas|E01|E01|E|Energy & Natural Resources")

    assert result is not None
    assert result["code"] == "E1300"
    assert result["name"] == "Oil & Gas"
    assert result["sector"] == "E"
    assert result["sector_name"] == "Energy & Natural Resources"
    assert result["parent_industry"] == "E01"


def test_parse_crp_line_header():
    """Test that header line is skipped."""
    from etl.industry import parse_crp_line

    result = parse_crp_line("Catcode|Catname|Catorder|Industry|Sector|SectorLong")
    assert result is None


def test_parse_crp_line_empty():
    """Test empty/blank lines."""
    from etl.industry import parse_crp_line

    assert parse_crp_line("") is None
    assert parse_crp_line("   ") is None


def test_parse_crp_categories_file(sample_crp_categories):
    """Test parsing multiple lines."""
    from etl.industry import parse_crp_line

    lines = sample_crp_categories.strip().split("\n")
    results = [parse_crp_line(line) for line in lines]
    results = [r for r in results if r is not None]

    assert len(results) == 6
    assert results[0]["code"] == "E1100"
    assert results[0]["sector_name"] == "Energy & Natural Resources"


def test_seed_industries_exist():
    """Test that seed industries cover all 13 sectors."""
    from etl.industry import SEED_INDUSTRIES

    sectors = {ind["sector"] for ind in SEED_INDUSTRIES}
    expected_sectors = {"A", "B", "C", "D", "E", "F", "H", "K", "M", "N", "Q", "W", "Y"}
    assert sectors == expected_sectors


def test_build_industry_hierarchy():
    """Test hierarchy building creates synthetic sector/parent entries."""
    from etl.industry import build_industry_hierarchy

    records = [
        {
            "code": "E1300",
            "name": "Oil & Gas",
            "sector": "E",
            "sector_name": "Energy & Natural Resources",
            "parent_industry": "E01",
        },
        {
            "code": "E1100",
            "name": "Alternative Energy",
            "sector": "E",
            "sector_name": "Energy & Natural Resources",
            "parent_industry": "E11",
        },
    ]

    result = build_industry_hierarchy(records)
    # Should include original 2 + synthetic entries for sector E, parent E01, parent E11
    assert len(result) >= 2
    codes = {r["code"] for r in result}
    assert "E1300" in codes
    assert "E1100" in codes
    assert "E" in codes  # synthetic sector entry
    # Original records preserve parent references
    originals = {r["code"]: r for r in result}
    assert originals["E1300"]["parent_industry"] == "E01"
    assert originals["E1100"]["parent_industry"] == "E11"
