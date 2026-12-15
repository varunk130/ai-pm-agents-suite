# Changelog

All notable changes to the AI PM Agents Suite.

## [Unreleased]

### Changed

- Used "vs." consistently in the README, comparison doc, and financial-analyst README.
- Capitalized Markdown in the stakeholder-translator README.
- Removed unreferenced pipeline code: the `timed` decorator and the `truncate_text`, `create_severity_badge`, `format_table`, `severity_to_number`, and `format_correlation` helpers (#18). Verified against the full pytest suite.
- Corrected the ai-gtm-skill-library reference in Related Work to 37 skills.
- `pipeline data` labels NPS, CSAT, and MRR correctly, formats MRR as currency, and signs percentage changes.
- Removed the duplicated sections from CONTRIBUTING.md and fixed its Python setup steps.
- Docs now describe the actual file-naming convention (PascalCase components, camelCase hooks and data).
- The root README opens with verbatim excerpts of pipeline output and a smaller badge row, and documents the retry policy.
- CI now runs `ruff check` and strict `mypy` on the pipeline package; the package passes both with no suppressions beyond line length and script import order.
- Cleaned up the lint findings: sorted imports and `__all__`, removed placeholder-free f-strings and an unused upstream lookup, switched to `datetime.UTC`, and marked the scripts executable.
- Applied `ruff format` across the pipeline package, scripts, and tests; CI now checks formatting.

### Fixed

- `pip install -e .` failed because setuptools discovered both `agents` and `pipeline`.
- `sanitize_output` left the last six digits of unseparated card numbers in place, and prefixed API keys (`sk-ant-`, `sk-proj-`, `github_pat_`) were not detected.
- Long numeric IDs were reported as phone numbers, and allowed email domains were case-sensitive.
- Orchestrator re-runs carried over errors from the previous run.
- The CLI exits non-zero when the pipeline fails, creates missing output directories, and honours `PIPELINE_LOG_LEVEL`.
- Duration and negative currency formatting at unit boundaries.
- Resetting the dashboard mid-run no longer lets the in-flight agent write into the reset state.
- Structured logs go to stderr, so `pipeline run --quiet` is quiet and stdout stays clean.
- Upstream validation errors name the missing `agent_N` outputs (`UpstreamMissingError`).
- `scripts/run_pipeline.py` exits non-zero on failure and honours `PIPELINE_LOG_LEVEL`.
- Copying agent output no longer throws when the clipboard API is unavailable or denied.
- `pipeline run --verbose` shows a summary for the Chief of Staff, PRD Architect, and Stakeholder Translator instead of only the agent name.
- Progress rows end with a check mark (or a red cross on failure) instead of staying on "Running Agent N...".
- Agent summaries and error messages are escaped before Rich renders them, so a `[/b]` in an exception no longer aborts the run and Pydantic error details are no longer swallowed.
- Long console summaries are cut at a word boundary with an ellipsis instead of mid-word.
- The PRD problem statement states the NPS drop in points ("NPS dropped 14 points (from 42 to 28)") instead of "80%-equivalent opportunity points", and gives the top themes' share of ARR at risk next to the total.
- Chief of Staff Option B names the two highest-ARR themes instead of naming Security & Compliance twice; Option A's ARR claim and description match its three target themes.
- The Metrics Narrator summary counts only critical findings as critical, the MRR finding no longer reads "a -7.37% decline", and the ARR concentration finding gives the top theme's share of the total.
- Data Scientist correlation insights use readable metric names ("churn rate", not `churn_rate`), and the retention funnel narrows at every stage with drop-offs measured against the previous stage.
- Stakeholder communications describe workstreams for the actual top-priority themes, read their NPS, churn, CSAT, and ticket figures from the trend data, and the executive call to action no longer repeats its deadline reason.

### Added

- GitHub Actions workflow covering the pytest suite, dashboard lint, and build.
- Accessible labels for the dashboard chat controls and toasts.
- Line-ending normalization to LF in `.gitattributes`.
- Opt-in retry policy for failing agents: `PIPELINE_MAX_RETRIES` (now honoured, bounded 0–10, default 0) or `pipeline run --max-retries N`, with exponential backoff and full jitter from `PIPELINE_RETRY_BACKOFF_SECONDS`. Only `TransientAgentError` is retried; any other exception, including missing upstream output, fails the agent immediately.
- `PipelineResult.agent_attempts`, `PipelineResult.agent_timings_ms` (agent run time, excluding retry backoff), and `PipelineResult.agent_wall_times_ms` (including backoff) in the JSON output.
- ARIA state on the inputs toggle, agent cards, stakeholder tabs, and copy button.

## [1.0.0] — 2026-05-29

Initial release.

### Added

- **6-agent pipeline** in `pipelines/feedback-to-strategy/`: customer-feedback-pipeline → data-scientist → metrics-narrator → chief-of-staff → prd-architect → stakeholder-translator (pipeline variant).
- **3 standalone agents** in `agents/`: decision-engine, financial-analyst, stakeholder-translator (standalone variant).
- **React 19 + Vite 7 dashboard** at the repo root with a custom `usePipelineRunner` hook.
- **Unified documentation** in `docs/`: overview, architecture, agent-catalog, comparison guide, and real use-case mapping.
- **Foundation files**: LICENSE (MIT), CONTRIBUTING.md, .gitignore, GitHub Copilot instructions, PR template, chore issue template.
- **Reconciliation decision** for the two stakeholder-translator variants in `agents/STAKEHOLDER_TRANSLATOR_NOTES.md`.
- **Hero image** in `assets/hero.svg` plus polished README header.

### Build status

- `npm run lint` — passes (no warnings)
- `npm run build` — passes
- `pytest` — passes
