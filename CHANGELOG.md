# Changelog

All notable changes to the AI PM Agents Suite.

## [Unreleased]

### Changed

- Used "vs." consistently in the README, comparison doc, and financial-analyst README.
- Capitalized Markdown in the stakeholder-translator README.
- Removed unreferenced pipeline code: the `timed` decorator and the `truncate_text`, `create_severity_badge`, `format_table`, `severity_to_number`, and `format_correlation` helpers (#18). Verified against the full pytest suite.
- Corrected the ai-gtm-skill-library reference in Related Work to 37 skills.

### Fixed

- `pip install -e .` failed because setuptools discovered both `agents` and `pipeline`.
- `sanitize_output` left the last six digits of unseparated card numbers in place, and prefixed API keys (`sk-ant-`, `sk-proj-`, `github_pat_`) were not detected.
- Long numeric IDs were reported as phone numbers, and allowed email domains were case-sensitive.
- Orchestrator re-runs carried over errors from the previous run.
- The CLI exits non-zero when the pipeline fails, creates missing output directories, and honours `PIPELINE_LOG_LEVEL`.
- Duration and negative currency formatting at unit boundaries.
- Resetting the dashboard mid-run no longer lets the in-flight agent write into the reset state.

### Added

- GitHub Actions workflow covering the pytest suite, dashboard lint, and build.
- Accessible labels for the dashboard chat controls and toasts.
- Line-ending normalization to LF in `.gitattributes`.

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
