# Incident review: uncommitted app.py overwritten

- Author: Sushil B
- Drafted with AI assistance: yes
- Date written: 30 December 2026
- Status: Final
- Time zone: Europe/London

## Summary

An untracked, uncommitted `app.py` in `week9/integration/` was overwritten when `Copy-Item` copied a supplied file of the same name over it, leaving no git history to recover the prior version. The problem surfaced at collection time when `pytest` raised `ImportError: cannot import name 'get_conn'`. A `week9-backup` folder was created after the overwrite to protect the remaining files, `app.py` was rebuilt, and the replacement was committed in `51c3100`.

## Impact

- Who was affected: Sushil B (working on the `week9-integration` branch)
- What was affected: `week9/integration/app.py` and the integration work depending on its previous exports
- How long: 25 minutes (21:40 to 22:05)
- How many: 1 file (`app.py`) overwritten; 0 tests ran (the 21:51 `pytest` run stopped at collection)
- Not affected: End users, external partners, other files preserved in `week9-backup`, and the `main` branch

## Detection

`pytest` stopped at collection with `ImportError: cannot import name 'get_conn'` at 21:51 (11 minutes after the 21:40 overwrite). Without `test_pipeline.py` importing `get_conn`, the missing symbol would likely have gone unnoticed until runtime startup or manual request testing.

## Timeline

| Time | What happened | Evidence |
|---|---|---|
| 23 Dec 19:31 | Initial `week9` scaffold files were created | Scaffold file dates |
| 29 Dec 21:35 | Repository status showed the folder only as `./`, hiding per-file state | `git status` showed the folder as `./` |
| 29 Dec 21:40 | `Copy-Item` overwrote the existing `app.py` with a supplied file of the same name | `app.py` modified time |
| 29 Dec 21:51 | Collection failed before any tests could execute | `pytest` `ImportError: cannot import name 'get_conn'` |
| 29 Dec 21:57 | Created a backup snapshot after the overwrite, protecting other files | `week9-backup` folder created |
| 29 Dec 21:59 | Rebuilt `app.py` to restore integration compatibility | Rebuilt `app.py` |
| 29 Dec 22:05 | Committed and pushed the rebuilt state | Commit `51c3100` |

## Root cause

The only copy of `app.py` was uncommitted and untracked, and the copy workflow could replace an existing file without stopping.

## Contributing factors

- The previous `app.py` had never been committed, so `git diff` could not have shown or recovered it.
- The folder was not listed before running `Copy-Item`.
- `Test-Path` returned `True`, but the guard did not halt the next command.

## What went well

- `test_pipeline.py` caught the missing `get_conn` export at collection before broader integration work continued.
- Creating `week9-backup` contained the rest of the workspace and prevented further collateral loss.

## What went badly

- The pre-overwrite `app.py` could not be recovered from git or from `week9-backup` (which was taken after the overwrite).
- No tests executed at 21:51 because collection failed first.

## Follow-up actions

| Action | Owner | Due date | Measurable outcome |
| --- | --- | --- | --- |
| Copy files only with a guarded command that stops if the target file exists | Sushil B | 2027-01-03 | Running it against an existing file leaves that file unchanged |
| Commit new scaffold files the day they are created | Sushil B | 2027-01-03 | `git status --short -uall week9` shows nothing untracked at the end of each session |
| Add a CI step that runs `week9/integration` tests | Sushil B | 2027-01-05 | A PR that removes `get_conn` fails CI |