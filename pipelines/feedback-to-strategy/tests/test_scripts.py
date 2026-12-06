"""
Tests for the standalone scripts in ``scripts/``.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from pipeline.models import PipelineResult

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def run_pipeline(monkeypatch):
    module = _load("run_pipeline")
    levels: list[str] = []
    monkeypatch.setattr(module, "configure_logging", lambda level: levels.append(level))
    module.levels = levels
    return module


def _stub_status(monkeypatch, module, status):
    result = PipelineResult(agent_outputs={}, total_duration_ms=1.0, status=status)
    monkeypatch.setattr(module.PipelineOrchestrator, "run", lambda self, verbose=True: result)


def test_run_pipeline_exits_nonzero_on_failure(monkeypatch, run_pipeline):
    _stub_status(monkeypatch, run_pipeline, "failed")
    with pytest.raises(SystemExit) as exc:
        run_pipeline.main()
    assert exc.value.code == 1


def test_run_pipeline_succeeds_and_honours_log_level(monkeypatch, run_pipeline):
    _stub_status(monkeypatch, run_pipeline, "success")
    monkeypatch.setenv("PIPELINE_LOG_LEVEL", "WARNING")
    run_pipeline.main()
    assert run_pipeline.levels == ["WARNING"]
