"""
Abstract base class for all pipeline agents.

Provides common structure — logging, timing, context accumulation — that
every agent in the sequential pipeline inherits.

Built by Varun Kulkarni.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

import structlog

from pipeline.config import AgentConfig


SUMMARY_MAX_CHARS = 200


def _shorten(text: str, limit: int = SUMMARY_MAX_CHARS) -> str:
    """Cut ``text`` to at most ``limit`` characters at a word boundary, adding '…'."""
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:—-") + "…"


class UpstreamMissingError(ValueError):
    """Raised when an agent runs without the upstream outputs it depends on."""

    def __init__(self, agent_name: str, missing: list[str]) -> None:
        self.agent_name = agent_name
        self.missing = list(missing)
        super().__init__(
            f"Input validation failed for {agent_name}: "
            f"missing upstream output(s) {', '.join(self.missing)}"
        )


class TransientAgentError(RuntimeError):
    """
    Raised by an agent when a failure may succeed if the agent is run again.

    The orchestrator retries only this error type (up to ``max_retries``);
    every other exception fails the agent on the first attempt. The bundled
    agents are deterministic and never raise it. An agent that calls an LLM
    or another network service should catch the client's retryable errors
    (timeouts, connection resets, HTTP 429 and 5xx) and re-raise them::

        try:
            response = client.messages.create(...)
        except (anthropic.APITimeoutError, anthropic.RateLimitError) as exc:
            raise TransientAgentError(f"{self.name}: {exc}") from exc

    Leave validation, parsing, and 4xx errors alone: retrying them repeats
    the same failure.
    """


class BaseAgent(ABC):
    """
    Abstract base class for every agent in the pipeline.

    Each agent receives the accumulated context from all upstream agents
    and produces a strongly-typed output that feeds into the next agent.
    """

    def __init__(self, config: AgentConfig | None = None) -> None:
        self._config = config
        self._logger = structlog.get_logger(agent=self.name)
        self._execution_time_ms: float = 0.0

    # ---- Identity properties (overridden by subclasses) ----

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable agent name."""

    @property
    @abstractmethod
    def agent_number(self) -> int:
        """1-based position in the pipeline."""

    @property
    @abstractmethod
    def cognitive_function(self) -> str:
        """The cognitive function this agent performs."""

    @property
    def color(self) -> str:
        """Display color for Rich console output."""
        return "#ffffff"

    @property
    def description(self) -> str:
        """Short description of this agent's purpose."""
        return ""

    # ---- Core interface ----

    @abstractmethod
    def process(self, context: dict[str, Any]) -> Any:
        """
        Run the agent's core logic.

        Args:
            context: Dictionary of all upstream agent outputs keyed by
                     ``agent_N`` where N is the agent number.

        Returns:
            A Pydantic model matching this agent's output contract.
        """

    def missing_upstream(self, context: dict[str, Any]) -> list[str]:
        """Return the required ``agent_N`` keys that are absent from ``context``."""
        return [key for key in self.required_upstream_agents if key not in context]

    def validate_input(self, context: dict[str, Any]) -> bool:
        """Validate that required upstream outputs are present."""
        missing = self.missing_upstream(context)
        if missing:
            self._logger.warning("missing_upstream_output", agent=self.name, missing=missing)
        return not missing

    @property
    def required_upstream_agents(self) -> list[str]:
        """List of ``agent_N`` keys this agent requires in context."""
        return [f"agent_{i}" for i in range(1, self.agent_number)]

    def format_output(self, output: Any) -> str:
        """Return a human-readable summary of the agent output."""
        if hasattr(output, "model_dump"):
            data = output.model_dump()
            summary = data.get("summary", data.get("executive_summary", ""))
            return f"[{self.name}] {_shorten(summary)}"
        return _shorten(str(output))

    # ---- Execution wrapper ----

    def run(self, context: dict[str, Any]) -> Any:
        """Execute the agent with logging and timing."""
        self._logger.info("agent_start", agent=self.name, number=self.agent_number)
        start = time.perf_counter()

        if not self.validate_input(context):
            missing = self.missing_upstream(context)
            self._logger.error("validation_failed", agent=self.name, missing=missing)
            raise UpstreamMissingError(self.name, missing)

        result = self.process(context)
        self._execution_time_ms = (time.perf_counter() - start) * 1000

        if hasattr(result, "processing_time_ms"):
            result.processing_time_ms = round(self._execution_time_ms, 2)

        self._logger.info(
            "agent_complete",
            agent=self.name,
            duration_ms=round(self._execution_time_ms, 2),
        )
        return result
