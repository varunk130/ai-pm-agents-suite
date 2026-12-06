"""
Tests for the CLI.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import json

from click.testing import CliRunner

from pipeline import cli
from pipeline.models import PipelineResult


def _stub_run(monkeypatch, status):
    result = PipelineResult(
        agent_outputs={}, total_duration_ms=1.0, timestamp="2026-01-01", status=status, errors=[]
    )
    # Configuring structlog here would bind it to CliRunner's temporary stdout.
    monkeypatch.setattr(cli, "configure_logging", lambda level: None)
    monkeypatch.setattr(cli.PipelineOrchestrator, "run", lambda self, verbose=True: result)


def test_run_exits_nonzero_when_pipeline_fails(monkeypatch):
    _stub_run(monkeypatch, "failed")
    assert CliRunner().invoke(cli.main, ["run", "--quiet"]).exit_code == 1


def test_run_exits_zero_on_success(monkeypatch):
    _stub_run(monkeypatch, "success")
    assert CliRunner().invoke(cli.main, ["run", "--quiet"]).exit_code == 0


def test_run_creates_missing_output_directory(monkeypatch, tmp_path):
    _stub_run(monkeypatch, "success")
    out = tmp_path / "reports" / "result.json"
    assert CliRunner().invoke(cli.main, ["run", "--quiet", "-o", str(out)]).exit_code == 0
    assert json.loads(out.read_text(encoding="utf-8"))["status"] == "success"


def test_run_honours_log_level_setting(monkeypatch):
    _stub_run(monkeypatch, "success")
    levels = []
    monkeypatch.setattr(cli, "configure_logging", lambda level: levels.append(level))
    monkeypatch.setenv("PIPELINE_LOG_LEVEL", "ERROR")
    assert CliRunner().invoke(cli.main, ["run", "--quiet"]).exit_code == 0
    assert levels == ["ERROR"]


def test_data_uses_readable_metric_labels():
    result = CliRunner().invoke(cli.main, ["data"])
    assert result.exit_code == 0
    for label in ("NPS", "CSAT", "MRR", "Churn Rate (%)"):
        assert label in result.output
    assert "Nps" not in result.output and "Mrr" not in result.output
    assert "$2,850,000" in result.output
    assert "+80.95%" in result.output
