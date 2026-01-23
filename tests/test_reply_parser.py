"""Tests for email reply address parsing."""

import pytest
from src.email.reply_parser import (
    parse_address_from_email,
    parse_structured_address,
    parse_freeform_address,
    clean_email_body,
)


class TestStructuredParsing:
    """Test parsing when customer follows our suggested format."""

    def test_full_structured_address(self):
        email = """
Name: John Smith
Street Address: 123 Main Street
City: Seattle
State: WA
ZIP Code: 98101
Phone: 206-555-1234
"""
        result = parse_address_from_email(email)
        assert result is not None
        assert "John Smith" in result
        assert "123 Main Street" in result
        assert "Seattle" in result
        assert "WA" in result
        assert "98101" in result

    def test_minimal_structured_address(self):
        email = """
Street: 456 Oak Ave
City: Portland
State: OR
Zip: 97201
"""
        result = parse_address_from_email(email)
        assert result is not None
        assert "456 Oak Ave" in result
        assert "Portland, OR 97201" in result


class TestFreeformParsing:
    """Test parsing free-form address text."""

    def test_standard_format(self):
        email = """
Hi! Here's my address:

Jane Doe
789 Pine Street
San Francisco, CA 94102

Thanks!
"""
        result = parse_address_from_email(email)
        assert result is not None
        assert "San Francisco" in result
        assert "CA" in result
        assert "94102" in result


class TestCleanEmailBody:
    """Test email cleanup functions."""

    def test_removes_quoted_reply(self):
        email = """My address is 123 Main St

> On Jan 1, you wrote:
> Please send your address
"""
        cleaned = clean_email_body(email)
        assert "123 Main St" in cleaned
        assert "On Jan 1" not in cleaned

    def test_removes_reply_marker(self):
        email = """123 Main St
Seattle, WA 98101

On Monday, January 1, 2024 at 10:00 AM orders@goodstoneinc.com wrote:
Please provide your address
"""
        cleaned = clean_email_body(email)
        assert "123 Main St" in cleaned
        assert "wrote:" not in cleaned
