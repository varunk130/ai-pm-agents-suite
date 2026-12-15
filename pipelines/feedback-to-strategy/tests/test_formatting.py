"""
Tests for formatting utilities.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import pytest

from pipeline.utils.formatting import format_currency, format_duration


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (-1, "0ms"),
        (0.045, "45ms"),
        (0.9996, "1.00s"),
        (1.234, "1.23s"),
        (59.999, "1m 0s"),
        (65.0, "1m 5s"),
        (3661.0, "1h 1m 1s"),
    ],
)
def test_format_duration(seconds, expected):
    assert format_duration(seconds) == expected


@pytest.mark.parametrize(
    ("amount", "decimals", "expected"),
    [
        (2500000, 0, "$2,500,000"),
        (-500, 0, "-$500"),
        (-1234.5, 2, "-$1,234.50"),
        (0, 0, "$0"),
        (-0.4, 0, "$0"),
    ],
)
def test_format_currency(amount, decimals, expected):
    assert format_currency(amount, decimals) == expected
