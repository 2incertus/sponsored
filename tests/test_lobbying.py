"""Tests for lobbying data ETL module."""

import pytest

from etl.lobbying import parse_bill_reference, parse_amount


class TestParseBillReference:
    def test_house_bill(self):
        assert parse_bill_reference("H.R.1234", 119) == "hr1234-119"

    def test_house_bill_no_dots(self):
        assert parse_bill_reference("HR1234", 119) == "hr1234-119"

    def test_senate_bill(self):
        assert parse_bill_reference("S.567", 119) == "s567-119"

    def test_house_joint_resolution(self):
        assert parse_bill_reference("H.J.RES.100", 119) == "hjres100-119"

    def test_senate_joint_resolution(self):
        assert parse_bill_reference("S.J.RES.42", 119) == "sjres42-119"

    def test_house_concurrent_resolution(self):
        assert parse_bill_reference("H.CON.RES.10", 119) == "hconres10-119"

    def test_house_resolution(self):
        assert parse_bill_reference("H.RES.50", 119) == "hres50-119"

    def test_with_spaces(self):
        assert parse_bill_reference("H.R. 1234", 119) == "hr1234-119"

    def test_invalid_reference(self):
        assert parse_bill_reference("Some random text", 119) is None

    def test_empty_string(self):
        assert parse_bill_reference("", 119) is None


class TestParseAmount:
    def test_simple_number(self):
        assert parse_amount("50000") == 50000.0

    def test_with_commas(self):
        assert parse_amount("1,234,567") == 1234567.0

    def test_with_dollar_sign(self):
        assert parse_amount("$50,000") == 50000.0

    def test_empty_string(self):
        assert parse_amount("") == 0.0

    def test_none_value(self):
        assert parse_amount("") == 0.0

    def test_invalid_value(self):
        assert parse_amount("N/A") == 0.0

    def test_decimal(self):
        assert parse_amount("1234.56") == 1234.56
