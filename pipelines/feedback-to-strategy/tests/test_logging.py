"""
Tests for the structured logging setup.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import structlog

from pipeline.utils.logging import configure_logging


def test_logs_go_to_stderr_not_stdout(capsys):
    try:
        configure_logging(level="INFO")
        structlog.get_logger().info("agent_start", agent="Data Scientist")
        captured = capsys.readouterr()
        assert captured.out == ""
        assert "agent_start" in captured.err
    finally:
        structlog.reset_defaults()


def test_log_level_filters_lower_levels(capsys):
    try:
        configure_logging(level="ERROR")
        structlog.get_logger().info("agent_start")
        assert "agent_start" not in capsys.readouterr().err
    finally:
        structlog.reset_defaults()
