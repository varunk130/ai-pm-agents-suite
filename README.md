<div align="center">

<img src="assets/hero.svg" alt="AI PM Agents Suite — A 6-agent pipeline plus 3 standalone copilots for product managers" width="100%"/>

# AI PM Agents Suite

**A unified collection of AI agents for product managers — a 6-agent orchestrated pipeline plus 3 standalone single-purpose agents, all in one place.**

[![CI](https://github.com/varunk130/ai-pm-agents-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/varunk130/ai-pm-agents-suite/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)
![React 19](https://img.shields.io/badge/react-19-61DAFB)
[![License: MIT](https://img.shields.io/badge/license-MIT-10B981)](./LICENSE)

[**Sample output**](#what-the-pipeline-produces) · [**Quick Start**](#quick-start) · [**What's Inside**](#whats-inside) · [**When to use which**](#when-to-use-which) · [**Documentation**](#documentation)

</div>

**Built by [Varun Kulkarni](https://github.com/varunk130)** · Works with Claude Code & GitHub Copilot · [Contributing](./CONTRIBUTING.md)

> **⚠️ Disclaimer:** All data in this project is entirely synthetic and mock-generated for demonstration purposes. No real customer data, proprietary information, or actual business metrics were used.

## What the pipeline produces

From 50 synthetic feedback tickets and six months of synthetic product metrics, one run of
`python -m pipeline.cli run --output results.json` produces (excerpts, verbatim):

| Agent | Output |
|-------|--------|
| 1. Customer Feedback Pipeline | Analyzed 50 synthetic tickets across 10 themes. Total ARR at risk: $76,410,000. Top priority: Security & Compliance. |
| 2. Data Scientist | Cross-referenced 10 themes against 6 metrics over 6 months. Identified 36 correlations and 3 customer cohorts. |
| 3. Metrics Narrator | NPS dropped from 42 to 28 (-33.33%) over 6 months. The decline is accelerating — the last 3 months saw a steeper drop than the first 3. |
| 4. Chief of Staff | **Recommended: Option A — Full-Stack Platform Hardening.** With an opportunity score of 80.2/100 and $76,410,000 ARR at risk, the data strongly supports a comprehensive approach. |
| 5. PRD Architect | *As an enterprise API consumer, I need consistent sub-second response times so that my integration doesn't timeout during peak hours.* Acceptance: P95 API latency ≤ 500ms under normal load · Success metric: Monthly churn reduction from 3.8% to ≤ 2.5% |
| 6. Stakeholder Translator | *Executive:* $550K investment with $5-8M annual revenue protection ROI · Decision needed within 2 weeks — before Q2 sprint planning locks |

> **How to read these numbers.** The agents are fixed Python rules. No model is called.
>
> - **ARR at risk is overstated.** The $76.4M adds up the full annual revenue of the account on every ticket, including low-severity ones. The same made-up company brings in about $32M a year.
> - **The recommendation is fixed text.** The pipeline always recommends Option A, whatever the feedback says. The investment and return figures are written by hand too.

The full result also carries the options and premortem, user stories and success metrics, and
tailored messages for engineering, the board, customers, and sales.

---

## What's Inside

```
ai-pm-agents-suite/
├── pipelines/feedback-to-strategy/     6-agent orchestrated pipeline
└── agents/                              3 standalone single-purpose agents
```

### 1️⃣ The 6-agent pipeline → end-to-end synthesis

Lives in [`pipelines/feedback-to-strategy/`](./pipelines/feedback-to-strategy/).

Turns **50 raw customer feedback tickets + 6 months of product metrics** into:

- A prioritized strategic recommendation
- A complete PRD
- 5 audience-tailored stakeholder communications

| # | Agent | Cognitive function |
|---|-------|--------------------|
| 1 | [Customer Feedback Pipeline](./pipelines/feedback-to-strategy/agents/01-customer-feedback-pipeline/) | Pattern Recognition |
| 2 | [Data Scientist](./pipelines/feedback-to-strategy/agents/02-data-scientist/) | Quantitative Validation |
| 3 | [Metrics Narrator](./pipelines/feedback-to-strategy/agents/03-metrics-narrator/) | Synthesis |
| 4 | [Chief of Staff](./pipelines/feedback-to-strategy/agents/04-chief-of-staff/) | Strategic Reasoning |
| 5 | [PRD Architect](./pipelines/feedback-to-strategy/agents/05-prd-architect/) | Specification |
| 6 | [Stakeholder Translator (pipeline)](./pipelines/feedback-to-strategy/agents/06-stakeholder-translator/) | Audience Adaptation |

### 2️⃣ Standalone agents → single-step skills

Live in [`agents/`](./agents/).

| Agent | Cognitive function | Use when |
|-------|--------------------|----------|
| [Decision Engine](./agents/decision-engine/) | Strategic Reasoning | A single decision needs multi-framework analysis |
| [Financial Analyst](./agents/financial-analyst/) | Quantitative Modeling | You need a defensible business case for a feature |
| [Stakeholder Translator (standalone)](./agents/stakeholder-translator/) | Audience Adaptation | One product update needs to be reshaped for 5 audiences |

---

## When to Use Which

| Situation | Reach for |
|-----------|-----------|
| You have qualitative + quantitative data and need an end-to-end synthesis into PRD + strategy + comms | **The 6-agent pipeline** |
| You have one decision that needs structured multi-framework analysis | **Decision Engine** |
| You need a feature business case with sensitivity analysis | **Financial Analyst** |
| You need to communicate a single update to 5 audiences | **Stakeholder Translator (standalone)** |

See [`docs/comparison.md`](./docs/comparison.md) for the full decision tree.

---

## Quick Start

```bash
# Frontend (React 19 + Vite 7 dashboard)
npm install
npm run dev          # http://localhost:5173

# Python pipeline orchestrator
python -m venv .venv
source .venv/bin/activate          # macOS / Linux
# Windows (PowerShell): .\.venv\Scripts\Activate.ps1
# Windows (cmd):        .\.venv\Scripts\activate.bat
pip install -r requirements.txt
cd pipelines/feedback-to-strategy
python -m pipeline.cli run
```

The React dashboard runs the full pipeline in the browser, streaming each agent's output as it works:

![AI PM Agents Suite dashboard](./agents/screenshots/ai-pm-dashboard.png)

## Retries

Agent retries are off by default: the bundled agents are deterministic and make
no network calls, so a failure would only repeat. Enable them with
`pipeline run --max-retries N` or `PIPELINE_MAX_RETRIES` for agents that call an
LLM or other network service. Only `TransientAgentError` is retried, with
exponential backoff and full jitter; any other error fails the agent at once.
`agent_timings_ms` in the JSON result is agent run time, and
`agent_wall_times_ms` adds the backoff. See the
[pipeline README](./pipelines/feedback-to-strategy/pipeline/README.md#retry-policy)
for how an agent should raise `TransientAgentError`.

## Documentation

- [`docs/overview.md`](./docs/overview.md) — what this suite is and how it's organized
- [`docs/architecture.md`](./docs/architecture.md) — how the pipeline and standalone agents are designed
- [`docs/agent-catalog.md`](./docs/agent-catalog.md) — quick reference for every agent
- [`docs/comparison.md`](./docs/comparison.md) — when to use the pipeline vs. a standalone agent
- [`docs/use-cases.md`](./docs/use-cases.md) — real PM scenarios mapped to agents

## Related projects

Part of a portfolio of AI agent and skill libraries:

- [`claude-code-skills`](https://github.com/varunk130/claude-code-skills) — 42 production-grade Claude Code skills across AI UX, AI marketing, finance, product, and strategy
- [`ai-gtm-skill-library`](https://github.com/varunk130/ai-gtm-skill-library) — 37 opinionated GTM skills across the full discover → renew lifecycle
- [`ai-ecosystem-partnerships`](https://github.com/varunk130/ai-ecosystem-partnerships) — 27 partnership skills from strategy to renewal, and a live demo of one partner deal from first need to renewal
- [`ai-customer-discovery-skills`](https://github.com/varunk130/ai-customer-discovery-skills) — turn raw customer signal into validated product opportunities
- [`ai-marketing-os`](https://github.com/varunk130/ai-marketing-os) — 9 marketing agents, 12 skills, end-to-end missions
- [`ai-legal-agents-skills-os`](https://github.com/varunk130/ai-legal-agents-skills-os) — one master legal agent, nine specialist skills

---

<p align="center"><sub>Built by <a href="https://github.com/varunk130">Varun Kulkarni</a> · MIT licensed · All data synthetic</sub></p>
