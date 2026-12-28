# Debugging log: exmergo/dex #2147

## Issue
- Main: https://github.com/exmergo/dex/issues/2147
  (reconcile of two added columns on one table leaves the YAML edit out of the plan)
- Backup: https://github.com/exmergo/dex/issues/2139
- Chosen: 2026-12-28

## Project rules to follow (from CONTRIBUTING.md)
- Python 3.11 to 3.14; work from `packages/dex-core`
- Setup: `uv sync --extra duckdb --extra bigquery --extra dev`
- Tests: `uv run pytest`
- From the repository root: `ruff check` and `ruff format` through `scripts/uvx_locked.py`
- A bug fix needs a changelog fragment: `changelog.d/<PR number>.fixed.md`
- No em dashes in shipped prose
- No paid contributions

## Baseline test result (before any change)
- <fill in during D2>

## Log
| # | Time | Hypothesis | Test | Result | Next |
|---|------|------------|------|--------|------|
|   |      |            |      |        |      |
