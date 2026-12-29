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

## Call path
1. Run finishes: runner.py (LiveRunner, started by the worker) calls _capture_engagement_memory()
2. Tags are built in engine/run/context.py from each finding's severity, repeats included
3. Saved by memory_repo.create_memory()
4. Served by GET /memory/engagements (routers/memory.py) using the EngagementMemory schema
5. Shown in KnowledgePage.tsx (table and summary dialog)

## Baseline test result (before any change)
- 29 Dec, Windows, upstream main at 25bcf92c, synced with --all-packages --all-extras --all-groups.
- packages/core: 2784 passed, 4 failed, 9 skipped.
- apps/api: 336 passed, 14 failed.
- apps/worker: 48 passed.
- 16 failures cannot find sh. 1 core VPN assertion is probably the same cause. 1 api failure is the Windows event loop. All happen before my change.

## Log
| # | Time | Hypothesis | Test | Result | Next |
|---|------|------------|------|--------|------|
|   |      |            |      |        |      |
| 1 | 29 Dec | Core import errors are from missing extras | uv sync --all-extras | Wrong, litellm and langgraph still missing | Check pyproject |
| 2 | 29 Dec | The libraries are in a dependency group | uv sync --all-groups | Right, core tests collect and run | Record baseline |
| 3 | 29 Dec | Repeats are created when the memory is saved | New core test | Confirmed, failed with repeated tags | Dedupe in context.py |
| 4 | 29 Dec | The API returns stored repeats unchanged | New api test | Confirmed, returned high, info, info, high | Dedupe in the schema |
| 5 | 29 Dec | Both changes fix it without breaking anything | All three suites | core 2785/4 failed, api 337/14 failed, worker 48 | Check the one new failure |
| 6 | 29 Dec | test_session_thread failure is intermittent, not from my change | Ran it 8 times | 8 passed | Leave chat code alone |
| 7 | 29 Dec | Failures left after rebase are not from my change | Compared failing test names with upstream/main | core identical; api differs only by test_session_thread, which failed on upstream/main only | Open PR https://github.com/martian56/redcell/pull/855 |
