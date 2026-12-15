"""
Tests for the pipeline orchestrator.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import io
import random
import time

import pytest
from rich.console import Console

from pipeline.agents.base import TransientAgentError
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


class _TransientFailingAgent(_FailingAgent):
    def run(self, context):
        raise TransientAgentError("rate limited")


class TestOrchestratorRerun:
    def test_rerun_does_not_carry_over_errors(self):
        orch = PipelineOrchestrator(PipelineConfig(max_retries=0))
        working = orch._agents
        orch._agents = [_FailingAgent()]
        assert orch.run(verbose=False).status == "failed"
        orch._agents = working
        second = orch.run(verbose=False)
        assert second.status == "success"
        assert second.errors == []

    def test_failed_agent_timing_is_reported(self):
        orch = PipelineOrchestrator(PipelineConfig(max_retries=0))
        orch._agents = [_FailingAgent()]
        assert "agent_1" in orch.run(verbose=False).agent_timings_ms

    def test_reset_keeps_errors_on_returned_result(self):
        orch = PipelineOrchestrator(PipelineConfig(max_retries=0))
        orch._agents = [_FailingAgent()]
        result = orch.run(verbose=False)
        orch.reset()
        assert len(result.errors) == 1


class _FlakyAgent:
    """Fails ``failures`` times, then delegates to a real agent."""

    def __init__(self, real, failures):
        self._real = real
        self.failures = failures
        self.calls = 0
        self.agent_number = real.agent_number
        self.name = real.name
        self.color = real.color

    def run(self, context):
        self.calls += 1
        if self.calls <= self.failures:
            raise TransientAgentError("model call timed out")
        return self._real.run(context)

    def format_output(self, output):
        return self._real.format_output(output)


def _orchestrator(max_retries, backoff=0.5):
    orch = PipelineOrchestrator(
        PipelineConfig(max_retries=max_retries, retry_backoff_seconds=backoff)
    )
    sleeps = []
    orch._sleep = sleeps.append
    orch._uniform = lambda low, high: high  # jitter pinned to the cap
    return orch, sleeps


class TestOrchestratorRetries:
    def test_transient_failure_is_retried_with_backoff(self):
        orch, sleeps = _orchestrator(max_retries=3)
        orch._agents[0] = flaky = _FlakyAgent(orch._agents[0], failures=2)
        result = orch.run(verbose=False)
        assert result.status == "success"
        assert flaky.calls == 3
        assert sleeps == [0.5, 1.0]
        assert result.agent_attempts["agent_1"] == 3
        assert result.agent_attempts["agent_2"] == 1

    def test_gives_up_after_max_retries(self):
        orch, sleeps = _orchestrator(max_retries=2)
        orch._agents = [_TransientFailingAgent()]
        result = orch.run(verbose=False)
        assert result.status == "failed"
        assert result.agent_attempts == {"agent_1": 3}
        assert sleeps == [0.5, 1.0]
        assert result.errors == ["Agent 1 (Failing) failed after 3 attempts: rate limited"]

    def test_non_transient_error_is_not_retried(self):
        orch, sleeps = _orchestrator(max_retries=3)
        orch._agents = [_FailingAgent()]
        result = orch.run(verbose=False)
        assert result.status == "failed"
        assert result.agent_attempts == {"agent_1": 1}
        assert sleeps == []
        assert result.errors == ["Agent 1 (Failing) failed: boom"]

    @pytest.mark.parametrize("exc", [TimeoutError("t"), ConnectionError("c"), ValueError("v")])
    def test_only_transient_agent_error_is_retried(self, exc):
        class Raiser(_FailingAgent):
            def run(self, context):
                raise exc

        orch, sleeps = _orchestrator(max_retries=3)
        orch._agents = [Raiser()]
        assert orch.run(verbose=False).agent_attempts == {"agent_1": 1}
        assert sleeps == []

    def test_zero_retries_fails_fast(self):
        orch, sleeps = _orchestrator(max_retries=0)
        orch._agents = [_TransientFailingAgent()]
        result = orch.run(verbose=False)
        assert result.agent_attempts == {"agent_1": 1}
        assert sleeps == []
        assert result.errors == ["Agent 1 (Failing) failed: rate limited"]

    def test_missing_upstream_is_not_retried(self):
        orch, sleeps = _orchestrator(max_retries=3)
        orch._agents = orch._agents[1:2]  # Data Scientist without Agent 1
        result = orch.run(verbose=False)
        assert result.status == "failed"
        assert result.agent_attempts == {"agent_2": 1}
        assert sleeps == []
        assert "missing upstream output(s) agent_1" in result.errors[0]

    def test_backoff_uses_full_jitter(self):
        orch, sleeps = _orchestrator(max_retries=3)
        bounds = []
        orch._uniform = lambda low, high: bounds.append((low, high)) or high / 4
        orch._agents = [_TransientFailingAgent()]
        orch.run(verbose=False)
        assert bounds == [(0, 0.5), (0, 1.0), (0, 2.0)]
        assert sleeps == [0.125, 0.25, 0.5]

    def test_jittered_delays_stay_within_cap(self):
        orch, sleeps = _orchestrator(max_retries=5)
        orch._uniform = random.Random(7).uniform
        orch._agents = [_TransientFailingAgent()]
        orch.run(verbose=False)
        caps = [0.5 * 2**n for n in range(5)]
        assert len(sleeps) == 5
        assert all(0 <= d <= cap for d, cap in zip(sleeps, caps, strict=True))
        assert sleeps != caps

    def test_agent_timings_exclude_backoff_sleep(self):
        orch, _ = _orchestrator(max_retries=1, backoff=0.2)
        orch._sleep = time.sleep
        orch._agents[0] = _FlakyAgent(orch._agents[0], failures=1)
        result = orch.run(verbose=False)
        assert result.status == "success"
        assert result.agent_timings_ms["agent_1"] < 200
        assert result.agent_wall_times_ms["agent_1"] >= 200
        assert result.agent_wall_times_ms["agent_1"] >= result.agent_timings_ms["agent_1"]

    def test_agent_timings_sum_every_attempt(self):
        class SlowTransient(_FailingAgent):
            def run(self, context):
                time.sleep(0.02)
                raise TransientAgentError("slow")

        orch, sleeps = _orchestrator(max_retries=2)
        orch._agents = [SlowTransient()]
        result = orch.run(verbose=False)
        assert result.agent_attempts == {"agent_1": 3}
        assert sleeps  # backoff was requested but stubbed out
        assert result.agent_timings_ms["agent_1"] >= 60

    def test_wall_times_reported_for_every_agent(self):
        result = PipelineOrchestrator().run(verbose=False)
        assert set(result.agent_wall_times_ms) == set(result.agent_timings_ms)
        for key, ms in result.agent_timings_ms.items():
            assert result.agent_wall_times_ms[key] >= ms

    def test_zero_backoff_does_not_sleep(self):
        orch, sleeps = _orchestrator(max_retries=1, backoff=0)
        orch._agents[0] = _FlakyAgent(orch._agents[0], failures=1)
        assert orch.run(verbose=False).status == "success"
        assert sleeps == []

    def test_attempts_reset_between_runs(self):
        orch, _ = _orchestrator(max_retries=1)
        orch._agents[0] = _FlakyAgent(orch._agents[0], failures=1)
        assert orch.run(verbose=False).agent_attempts["agent_1"] == 2
        assert orch.run(verbose=False).agent_attempts["agent_1"] == 1

    def test_retries_are_off_by_default(self):
        orch = PipelineOrchestrator()
        sleeps = []
        orch._sleep = sleeps.append
        orch._agents = [_FailingAgent()]
        result = orch.run(verbose=False)
        assert PipelineConfig().max_retries == 0
        assert result.agent_attempts == {"agent_1": 1}
        assert sleeps == []

    @pytest.mark.parametrize("value", [-1, 11])
    def test_max_retries_is_bounded(self, value):
        with pytest.raises(ValueError):
            PipelineConfig(max_retries=value)


class TestOrchestratorAsync:
    async def test_run_async_matches_sync(self):
        result = await PipelineOrchestrator().run_async(verbose=False)
        assert result.status == "success"
        assert len(result.agent_outputs) == 6


def _captured_orchestrator(**config):
    orch = PipelineOrchestrator(PipelineConfig(**config))
    orch.console = Console(file=io.StringIO(), width=200, color_system=None)
    return orch


class TestVerboseOutput:
    def test_progress_rows_finish_with_a_check_mark(self):
        orch = _captured_orchestrator()
        orch.run(verbose=True)
        out = orch.console.file.getvalue()
        for agent in orch.agents:
            assert f"✓ Agent {agent.agent_number}: {agent.name}" in out
        assert "Running Agent" not in out

    def test_failed_agent_row_is_marked_failed(self):
        orch = _captured_orchestrator(max_retries=0)
        orch._agents = [_FailingAgent()]
        orch.run(verbose=True)
        out = orch.console.file.getvalue()
        assert "✗ Agent 1: Failing" in out
        assert "Running Agent" not in out

    def test_error_text_is_not_parsed_as_markup(self):
        class _BracketError(_FailingAgent):
            def run(self, context):
                raise ValueError("bad value [/b] [type=value_error, input_value=3]")

        orch = _captured_orchestrator(max_retries=0)
        orch._agents = [_BracketError()]
        result = orch.run(verbose=True)
        assert result.status == "failed"
        out = orch.console.file.getvalue()
        assert "[/b] [type=value_error, input_value=3]" in out

    def test_summary_text_is_not_parsed_as_markup(self):
        orch = _captured_orchestrator()
        agent = orch.agents[0]
        original = agent.format_output
        agent.format_output = lambda output: original(output) + " [/i] [link=x]"
        orch.run(verbose=True)
        assert "[/i] [link=x]" in orch.console.file.getvalue()
