"""
Tests for the pipeline orchestrator.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations


from pipeline.config import PipelineConfig
from pipeline.models import PipelineResult
from pipeline.orchestrator import PipelineOrchestrator


class TestOrchestratorInit:
    def test_default_initialization(self):
        orch = PipelineOrchestrator()
        assert len(orch.agents) == 6

    def test_agents_in_order(self):
        orch = PipelineOrchestrator()
        numbers = [a.agent_number for a in orch.agents]
        assert numbers == [1, 2, 3, 4, 5, 6]

    def test_custom_config(self):
        config = PipelineConfig()
        orch = PipelineOrchestrator(config)
        assert orch.config is config


class TestOrchestratorRun:
    def test_full_pipeline_run(self):
        orch = PipelineOrchestrator()
        result = orch.run(verbose=False)
        assert isinstance(result, PipelineResult)
        assert result.status == "success"

    def test_all_agents_produce_output(self):
        orch = PipelineOrchestrator()
        result = orch.run(verbose=False)
        assert len(result.agent_outputs) == 6

    def test_outputs_keyed_correctly(self):
        orch = PipelineOrchestrator()
        result = orch.run(verbose=False)
        expected_keys = {f"agent_{i}" for i in range(1, 7)}
        assert set(result.agent_outputs.keys()) == expected_keys

    def test_timing_recorded(self):
        orch = PipelineOrchestrator()
        result = orch.run(verbose=False)
        assert result.total_duration_ms > 0

    def test_per_agent_timings_in_result(self):
        result = PipelineOrchestrator().run(verbose=False)
        assert set(result.agent_timings_ms) == {f"agent_{i}" for i in range(1, 7)}
        assert all(ms >= 0 for ms in result.agent_timings_ms.values())
        # Allow for rounding each value to 2 decimal places.
        assert sum(result.agent_timings_ms.values()) <= result.total_duration_ms + 0.1

    def test_timestamp_present(self):
        orch = PipelineOrchestrator()
        result = orch.run(verbose=False)
        assert len(result.timestamp) > 0

    def test_no_errors_on_success(self):
        orch = PipelineOrchestrator()
        result = orch.run(verbose=False)
        assert len(result.errors) == 0

    def test_result_serializable(self):
        orch = PipelineOrchestrator()
        result = orch.run(verbose=False)
        data = result.model_dump()
        assert isinstance(data, dict)
        assert "agent_outputs" in data


class TestOrchestratorGetOutput:
    def test_get_agent_output_after_run(self):
        orch = PipelineOrchestrator()
        orch.run(verbose=False)
        output = orch.get_agent_output(1)
        assert output is not None

    def test_get_nonexistent_output(self):
        orch = PipelineOrchestrator()
        output = orch.get_agent_output(99)
        assert output is None


class TestOrchestratorReset:
    def test_reset_clears_state(self):
        orch = PipelineOrchestrator()
        orch.run(verbose=False)
        assert orch.get_agent_output(1) is not None
        orch.reset()
        assert orch.get_agent_output(1) is None


class _FailingAgent:
    agent_number = 1
    name = "Failing"
    color = "red"

    def run(self, context):
        raise RuntimeError("boom")


class TestOrchestratorRerun:
    def test_rerun_does_not_carry_over_errors(self):
        orch = PipelineOrchestrator()
        working = orch._agents
        orch._agents = [_FailingAgent()]
        assert orch.run(verbose=False).status == "failed"
        orch._agents = working
        second = orch.run(verbose=False)
        assert second.status == "success"
        assert second.errors == []

    def test_failed_agent_timing_is_reported(self):
        orch = PipelineOrchestrator()
        orch._agents = [_FailingAgent()]
        assert "agent_1" in orch.run(verbose=False).agent_timings_ms

    def test_reset_keeps_errors_on_returned_result(self):
        orch = PipelineOrchestrator()
        orch._agents = [_FailingAgent()]
        result = orch.run(verbose=False)
        orch.reset()
        assert len(result.errors) == 1


class TestOrchestratorAsync:
    async def test_run_async_matches_sync(self):
        result = await PipelineOrchestrator().run_async(verbose=False)
        assert result.status == "success"
        assert len(result.agent_outputs) == 6
