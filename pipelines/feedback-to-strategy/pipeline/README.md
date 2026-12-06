# AI PM Agents Suite — Feedback-to-Strategy Pipeline

**Built by Varun Kulkarni** · Works with Claude Code and GitHub Copilot

Sequential agent orchestration for product management workflows. The pipeline
runs 6 AI agents that transform raw customer feedback into strategic
recommendations and stakeholder communications.

> ⚠️ **All data is 100% synthetic and fictional.** No real customer data, no API
> keys, no secrets. Strict security, governance, and confidentiality alignment.

## Pipeline Agents

| # | Agent | Cognitive Function |
|---|-------|--------------------|
| 1 | Customer Feedback Pipeline | Pattern Recognition & Synthesis |
| 2 | Data Scientist | Statistical Analysis & Correlation |
| 3 | Metrics Narrator | Narrative Intelligence & Forecasting |
| 4 | Chief of Staff | Strategic Reasoning & Decision Framing |
| 5 | PRD Architect | Structured Documentation & Specification |
| 6 | Stakeholder Translator | Audience-Adaptive Communication |

## Installation

```bash
# From the repo root:
cd pipelines/feedback-to-strategy
pip install -e ".[dev]"
```

> **Note:** `pyproject.toml` lives in `pipelines/feedback-to-strategy/`, one level
> above this README, so run the install from there rather than the repo root.

## Usage

### CLI

```bash
# Run the full pipeline
pipeline run

# List all agents
pipeline agents

# Show agent details
pipeline agent 3

# Show input data summary
pipeline data

# Run with JSON output
pipeline run --output results.json

# Retry a failing agent up to 5 extra times (0 disables retries)
pipeline run --max-retries 5
```

### Retry policy

Retries are off by default. The bundled agents are deterministic and make no
network calls, so re-running a failed agent gives the same failure and only
delays the report. The number of extra attempts comes from `--max-retries`, then
`PIPELINE_MAX_RETRIES`, then the default of 0. Retries back off exponentially
with full jitter: before retry *n* the pipeline sleeps a random time between 0
and `PIPELINE_RETRY_BACKOFF_SECONDS * 2^(n-1)` (caps of 0.5s, 1s, 2s, ... by
default), so parallel runs that hit the same rate limit spread out.

Only `TransientAgentError` (from `pipeline.agents.base`) is retried. Any other
exception, including missing upstream output, fails the agent on the first
attempt. An agent that calls an LLM or other network service should catch the
client's retryable errors (timeouts, rate limits, 5xx) and re-raise them as
`TransientAgentError`; validation and parsing errors should propagate as-is.

The JSON result records, for every agent, `agent_attempts`, `agent_timings_ms`
(time spent running the agent, summed over attempts and excluding backoff), and
`agent_wall_times_ms` (wall-clock time including backoff sleeps).

### Programmatic

```python
from pipeline import PipelineOrchestrator

orchestrator = PipelineOrchestrator()
result = orchestrator.run(verbose=True)

# Access individual agent outputs
agent1_output = orchestrator.get_agent_output(1)
```

## Testing

```bash
pytest                       # Run all tests
pytest tests/test_security.py  # Run a specific test file
pytest -v                    # Verbose output
```

## Scripts

```bash
python scripts/run_pipeline.py        # Run with Rich output
python scripts/analyze_data.py        # Analyze synthetic data
python scripts/validate_outputs.py    # Validate all agent outputs
```

## Security

- No real customer data — all 50 feedback tickets are synthetic
- No API keys committed — use environment variables
- PII detection and sanitization utilities included
- All outputs validated against Pydantic schemas
