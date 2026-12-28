# Debugging log: martian56/redcell #541

## Issue
- Main: https://github.com/martian56/redcell/issues/541
  (engagement memory tags repeat the severity of every finding)
- Planned scope: remove duplicate tags. Richer tags and row changes only if the owner asks.
- Chosen: 2026-12-28

## Issues checked and not taken
- exmergo/dex #2147, #2139, #2136: open pull requests already existed
- martian56/redcell #501: already fixed by merged PR #728

## Project rules to follow (from CONTRIBUTING.md)
- Python 3.12+, uv, Docker
- Start infra: `docker compose -f docker-compose.dev.yml up -d redis postgres seaweedfs`
- Tests: `uv run pytest` (a recent PR ran core, api and worker separately)
- Branch name starts with `fix/`
- No code comments, no em dashes, plain wording
- PR asks to confirm pytest, typecheck and build pass
- Security testing tool: run tests only, never point it at a system

## Baseline test result (before any change)
- <fill in during D2>

## Log
| # | Time | Hypothesis | Test | Result | Next |
|---|------|------------|------|--------|------|
|   |      |            |      |        |      |
