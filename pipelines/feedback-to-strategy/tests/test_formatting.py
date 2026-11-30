"""
Tests for formatting utilities.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import pytest

from pipeline.utils.formatting import format_duration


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
