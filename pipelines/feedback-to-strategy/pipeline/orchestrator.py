"""
Pipeline orchestrator — sequential execution of all 6 agents.

Manages the agent chain, context accumulation, timing, error handling,
and Rich console output. Supports both synchronous and async execution.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import asyncio
import random
import time
from datetime import datetime, timezone
from typing import Any, Literal

import structlog
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.table import Table

from pipeline.agents.base import BaseAgent, TransientAgentError
from pipeline.agents.chief_of_staff import ChiefOfStaffAgent
from pipeline.agents.data_scientist import DataScientistAgent
from pipeline.agents.feedback_pipeline import FeedbackPipelineAgent
from pipeline.agents.metrics_narrator import MetricsNarratorAgent
from pipeline.agents.prd_architect import PRDArchitectAgent
from pipeline.agents.stakeholder_translator import StakeholderTranslatorAgent
from pipeline.config import PipelineConfig
from pipeline.models import PipelineResult

logger = structlog.get_logger()

# Default agent instantiation order
AGENT_CLASSES: list[type[BaseAgent]] = [
    FeedbackPipelineAgent,
    DataScientistAgent,
    MetricsNarratorAgent,
    ChiefOfStaffAgent,
    PRDArchitectAgent,
    StakeholderTranslatorAgent,
]


class PipelineOrchestrator:
    """
    Orchestrates the sequential execution of the 6-agent pipeline.

    Each agent receives the full accumulated context from all previous agents.
    Results are collected into a ``PipelineResult`` with timing information.
    """

    def __init__(self, config: PipelineConfig | None = None) -> None:
        self.config = config or PipelineConfig()
        self.console = Console()
        self._agents: list[BaseAgent] = []
        self._results: dict[str, Any] = {}
        self._agent_timings: dict[str, float] = {}
        self._agent_wall_times: dict[str, float] = {}
        self._agent_attempts: dict[str, int] = {}
        self._errors: list[str] = []
        self._sleep = time.sleep
        self._uniform = random.uniform
        self._initialize_agents()

    def _initialize_agents(self) -> None:
        """Instantiate all agents from the class registry."""
        for agent_cls in AGENT_CLASSES:
            agent = agent_cls()
            # Only include if the matching config is enabled
            try:
                cfg = self.config.get_agent(agent.agent_number)
                if cfg.enabled:
                    self._agents.append(agent)
            except ValueError:
                # Agent not in config — include with defaults
                self._agents.append(agent)

    def _run_with_retries(self, agent: BaseAgent, context: dict[str, Any]) -> Any:
        """
        Run ``agent``, retrying it only when it raises ``TransientAgentError``.

        Up to ``max_retries`` extra attempts are made. Backoff uses full
        jitter: before retry ``n`` the orchestrator sleeps a random time in
        ``[0, retry_backoff_seconds * 2**(n-1)]`` (n starting at 1), so concurrent pipelines hitting
        the same rate limit do not retry in lockstep. Any other
        exception (including missing upstream output) propagates on the first
        attempt, because re-running a deterministic failure reproduces it.
        The attempt count and the time spent inside ``agent.run`` (summed
        over attempts, excluding backoff sleeps) are recorded whether the
        agent succeeds or not.
        """
        key = f"agent_{agent.agent_number}"
        max_retries = self.config.max_retries
        attempt = 0
        self._agent_timings[key] = 0.0
        while True:
            attempt += 1
            self._agent_attempts[key] = attempt
            try:
                return self._timed_attempt(key, agent, context)
            except TransientAgentError as exc:
                if attempt > max_retries:
                    raise
                cap = self.config.retry_backoff_seconds * 2 ** (attempt - 1)
                delay = self._uniform(0, cap)
                logger.warning(
                    "agent_retry",
                    agent=agent.name,
                    attempt=attempt,
                    max_attempts=max_retries + 1,
                    delay_s=round(delay, 3),
                    backoff_cap_s=cap,
                    error=str(exc),
                )
                if delay:
                    self._sleep(delay)

    def _timed_attempt(self, key: str, agent: BaseAgent, context: dict[str, Any]) -> Any:
        """Run one attempt of ``agent`` and add its duration to ``agent_timings``."""
        start = time.perf_counter()
        try:
            return agent.run(context)
        finally:
            self._agent_timings[key] += (time.perf_counter() - start) * 1000

    @property
    def agents(self) -> list[BaseAgent]:
        """Return the ordered list of agents."""
        return list(self._agents)

    def _print_header(self) -> None:
        """Print the pipeline execution header."""
        self.console.print()
        self.console.print(
            Panel(
                "[bold cyan]AI PM Agents Suite — Feedback-to-Strategy Pipeline[/bold cyan]\n"
                "[dim]Sequential agent orchestration for product management[/dim]\n"
                f"[dim]Agents: {len(self._agents)} | "
                f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}[/dim]",
                title="🤖 Pipeline Execution",
                border_style="cyan",
            )
        )

    def _print_agent_result(self, agent: BaseAgent, output: Any, duration_ms: float) -> None:
        """Print a summary panel for an agent's result."""
        summary = escape(agent.format_output(output))
        self.console.print(
            Panel(
                f"[bold]{summary}[/bold]\n"
                f"[dim]Duration: {duration_ms:.0f}ms[/dim]",
                title=f"Agent {agent.agent_number}: {agent.name}",
                border_style=agent.color,
            )
        )

    def _print_summary(self, total_ms: float) -> None:
        """Print the final execution summary table."""
        table = Table(title="Pipeline Execution Summary", border_style="green")
        table.add_column("Agent", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Duration", justify="right")

        for agent in self._agents:
            key = f"agent_{agent.agent_number}"
            status = "✅ Success" if key in self._results else "❌ Failed"
            attempts = self._agent_attempts.get(key, 1)
            if attempts > 1:
                status += f" ({attempts} attempts)"
            duration = self._agent_timings.get(key, 0)
            table.add_row(
                f"{agent.agent_number}. {agent.name}",
                status,
                f"{duration:.0f}ms",
            )

        table.add_row("", "", "─" * 10, style="dim")
        table.add_row("[bold]Total[/bold]", "", f"[bold]{total_ms:.0f}ms[/bold]")
        self.console.print()
        self.console.print(table)

    def run(self, verbose: bool = True) -> PipelineResult:
        """
        Execute all agents sequentially with context accumulation.

        Args:
            verbose: If True, print Rich console output during execution.

        Returns:
            PipelineResult with all agent outputs and timing data.
        """
        self.reset()

        if verbose:
            self._print_header()

        context: dict[str, Any] = {}
        start_total = time.perf_counter()

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            TimeElapsedColumn(),
            console=self.console,
            disable=not verbose,
        ) as progress:
            for agent in self._agents:
                task_id = progress.add_task(
                    f"Running Agent {agent.agent_number}: {agent.name}...",
                    total=None,
                )

                key = f"agent_{agent.agent_number}"
                start_agent = time.perf_counter()
                try:
                    output = self._run_with_retries(agent, context)
                    self._agent_wall_times[key] = (time.perf_counter() - start_agent) * 1000
                    duration_ms = self._agent_timings[key]

                    context[key] = output
                    self._results[key] = output

                    progress.update(
                        task_id,
                        description=f"[green]✓[/green] Agent {agent.agent_number}: {agent.name}",
                        total=1,
                        completed=1,
                    )
                    if verbose:
                        self._print_agent_result(agent, output, duration_ms)

                except Exception as exc:
                    self._agent_wall_times[key] = (time.perf_counter() - start_agent) * 1000
                    attempts = self._agent_attempts.get(key, 1)
                    suffix = f" after {attempts} attempts" if attempts > 1 else ""
                    error_msg = f"Agent {agent.agent_number} ({agent.name}) failed{suffix}: {exc}"
                    self._errors.append(error_msg)
                    logger.error("agent_failed", agent=agent.name, error=str(exc))
                    progress.update(
                        task_id,
                        description=f"[red]✗ Agent {agent.agent_number}: {agent.name}[/red]",
                        total=1,
                        completed=1,
                    )

                    if verbose:
                        self.console.print(
                            f"  [red]✗ {agent.name} failed: {escape(str(exc))}[/red]"
                        )

        total_ms = (time.perf_counter() - start_total) * 1000

        if verbose:
            self._print_summary(total_ms)

        status: Literal["success", "partial", "failed"] = "success" if not self._errors else ("partial" if self._results else "failed")

        return PipelineResult(
            agent_outputs={k: v.model_dump() for k, v in self._results.items()},
            total_duration_ms=round(total_ms, 2),
            agent_timings_ms={k: round(v, 2) for k, v in self._agent_timings.items()},
            agent_wall_times_ms={k: round(v, 2) for k, v in self._agent_wall_times.items()},
            agent_attempts=dict(self._agent_attempts),
            timestamp=datetime.now(timezone.utc).isoformat(),
            status=status,
            errors=list(self._errors),
        )

    async def run_async(self, verbose: bool = True) -> PipelineResult:
        """
        Async wrapper around the synchronous pipeline run.

        The agents themselves are CPU-bound (no I/O), so this runs the
        synchronous pipeline in a thread executor to avoid blocking the
        event loop.
        """
        return await asyncio.to_thread(self.run, verbose)

    def get_agent_output(self, agent_number: int) -> Any:
        """Retrieve the output for a specific agent after a run."""
        key = f"agent_{agent_number}"
        return self._results.get(key)

    def reset(self) -> None:
        """Reset the orchestrator for a fresh run."""
        self._results.clear()
        self._agent_timings.clear()
        self._agent_wall_times.clear()
        self._agent_attempts.clear()
        self._errors.clear()
