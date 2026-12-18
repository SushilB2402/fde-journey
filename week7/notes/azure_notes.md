# Azure Week 7 Notes

## Subscription & Account
- **Plan / Offer:** Azure Free Account (`Azure Plan` with 30-day $200 credit + 12-month free services tier)
- **Free Credit Amount & Expiry:** **$200 credit** for the first 30 days (ending around **14 Jan 2027**, or earlier if exhausted; Marketplace excluded), alongside **12-month free service allowances** active from **2026-12-15** (matches `notes/cost_notes.md`; delete `rg-fde-week7` after Week 7 to avoid charges)

## Environment & Scope
- **Region:** `uksouth`
- **Resource Group:** `rg-fde-week7` (tagged `project=fde-week7`, `owner=srbhosale`)

## Planned Resource Names (No Secrets or Keys)
- **Container Registry (lowercase letters/digits only, globally unique):** `acrfdew7srb`
- **Container Apps Environment:** `cae-fde-week7-srb`
- **Container App:** `ca-fde-week7`
- **PostgreSQL Flexible Server (globally unique):** `pg-fde-week7-srb`
- **Key Vault (globally unique):** `kv-fde-week7-srb` (not used; see S2)

## S1 · Set a budget alert and cost guardrails (2026-12-15, 1.0 h)
**Goal:** a budget alert that emails me, and a written estimate of what each resource will cost, before creating anything that bills.

**Do**
1. Read the Cost Management introduction: a budget alert is a notification, not a spending cap.
2. Created a monthly budget `budget-fde-week7` on the subscription: £25.00, alerts at 50% actual, 90% actual and 100% forecast, with my email set. Checked in the portal and with `az consumption budget list` (name, 25.0, Monthly).
3. Wrote `week7/notes/cost_notes.md`: one row per planned resource with SKU, estimate (Azure pricing calculator, checked 2026-12-15) and whether the free account covers it. Total about £17.50 to £28.50 per month; Postgres is the largest at about £13.50.
4. Tagged the group: `az group update --name rg-fde-week7 --tags project=fde-week7 owner=srbhosale`. The result shows `provisioningState` Succeeded and both tags. The Cost analysis tag filter is still to check once resources exist.
5. Recorded the end-of-week decision: delete everything on Sun 20 Dec 2026 with the group delete command, kept as text only. Stopping Postgres is not enough because storage still bills and the server restarts after 7 days.

**Checkpoint:** met. The budget shows three alert thresholds and my email, and `cost_notes.md` lists every planned resource with an estimate.

**Pitfalls**
- I ran the group delete command during step 5 instead of only writing it down. The group had nothing in it yet, so no harm. I recovered with `az group exists`, then create or update with tags, and the group is back with both tags. The command now lives in the notes as text.
- Budgets send alerts only; nothing stops resources at the limit, and cost data can lag by up to a day.
- The Cost analysis tag filter only matches resources created after tagging, so check it now that resources exist.
- The calendar reminder for Sunday evening still needs to exist outside the notes (to confirm).

## Container Registry & Images (D2)
- **Registry:** `acrfdew7srb.azurecr.io` (`Basic` SKU, in `rg-fde-week7` / `uksouth`, admin user disabled)
- **Pinned Release Image (`v1` — local `linux/amd64` build & push):**
  - **Reference:** `acrfdew7srb.azurecr.io/fde-api:v1`
  - **Digest:** `sha256:a216557d382edc4ec9ba024499cc24a9a9db81df7dffb9cc1980cbb14fc30403`
  - **Runtime & Size:** `appuser`, `509792248` bytes (~486.2 MiB)
- **Cloud Build Check (`az acr build`):**
  - Supported on this subscription; tested via run `db1` (`sha256:d285a41dc4aa4c539415da9b37ed1e3695a868a7db3e8f3b4dd01ea891cd78d1`) and run `db2` (`sha256:b622a88d520d396ec688900f31405a42376d1733932fc31bd58c88afe12d4a8c`), which moved `v1-cloud` on re-push.
  - Because mutable tags move when re-pushed, deployments use pinned version tags or immutable digests (`@sha256:...`), not `v1-cloud`.
  - Deleted `fde-api:v1-cloud` (`sha256:b622a88d520d396ec688900f31405a42376d1733932fc31bd58c88afe12d4a8c`); removed obsolete `v2` and `v3` tags after rolling forward to `v4`.
- **Security, Context & Layer Review:**
  - Confirmed `.dockerignore` excludes `.venv/`, `data/`, `.git/`, `.env`, `.env.*` (except `!.env.example`), `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, and `*.db`.
  - Verified via `docker history --no-trunc` with no `.env`, passwords, keys, or secret `ARG`/`ENV` values; runs as non-root `appuser` (`USER appuser`) on port `8000`.

## Container Apps Environment & Managed Postgres (D3)
- **Container Apps Environment:** `cae-fde-week7-srb` (`uksouth`, `Consumption` workload profile, static IP `4.158.53.183`, default domain `gentlewater-6beeb1d2.uksouth.azurecontainerapps.io`)
- **Log Analytics Workspace (for M1):** `workspace-rgfdeweek79ZIv` (`customerId` / Workspace ID: `83e48af1-cb25-44e6-8089-db98d5b7dab1`)
- **PostgreSQL Flexible Server:** `pg-fde-week7-srb` (`uksouth`, `Burstable` tier, `Standard_B1ms`, `32` GB storage, PostgreSQL `16`, admin user `pgadmin`, `sslmode=require`)
- **Application Database & Role:** Database `records_db` owned by non-admin role `app_user` (schema `public` privileges granted to `app_user`; `CREATE DATABASE` executed outside a transaction block)
- **Data Seeding & Row Count Verification:**
  - Seeded from laptop via `python -m app.seed` using session-only environment variables (`DATABASE_URL` with `sslmode=require`, `POSTGRES_*`, `SEED_DATA_PATH=data/loaded.csv`, `SEED_REPORT_PATH=seed/latest.md`, `SEED_RUN_ID=azure_d3_seed`); `.env` untouched.
  - Local Compose and cloud counts reconciled across `records` (`85,684` rows), `rejected_records` (`0` rows), and `quality_results` (`11` rows).
  - Seeding is not run automatically on container startup.

## Container App Deployment & Verification (D4 — 2026-12-16)
- **Live Deployment:** `fde-api:v4` (digest `sha256:bc524f7a344976987e8d043b1bb4a342136688d1ed8f73eb85cd5708ac25f841`) on Azure Container App `ca-fde-week7` (latest active revision `ca-fde-week7--0000006`, newer revisions follow each secret rotation), URL `https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io`.
- **Secrets & Env Config:** Secret references `db-password` and `api-key` bound via `secretref`; SSL mode configured via `POSTGRES_SSLMODE=require` (`PGSSLMODE` removed). Scaling capped at 1 replica with scale-to-zero enabled.
- **Root Cause & Fix:**
  - Initial `503` responses on `/health` (`"database":"down"`) were caused by password authentication failure for `app_user` due to an outdated `db-password` secret on `ca-fde-week7`; updating `db-password` and forcing a new revision resolved connectivity (`200 OK`, `{"status":"ok","database":"up"}`, and `/records?limit=5` returning `total: 85684` with `X-API-Key`).
  - An intermediate `v3` image failed at startup due to a stray markdown fence line at line 230 of `app/main.py`, which was stripped and verified with `py_compile` before building `v4`.
- **Operational Lesson:** When `/health` reports `database: down`, inspect console/Log Analytics logs first before changing environment or SSL settings. `az containerapp exec` failing when a replica has scaled to zero is expected.
- **Networking & Auth Rotation:** PostgreSQL Flexible Server `pg-fde-week7-srb` firewall rules include the workstation IP rule (`FirewallIPAddress_2026-12-16_14-1-22`) and `AllowAzureServices`; `pgadmin` password rotation was completed via interactive prompt and verified via pgAdmin login (no secret values recorded).

## Smoke Test & Deployed URL (D5 — 2026-12-16)
- **Script:** `scripts/smoke_test.py` (in `week7/project2`, also committed earlier in `week6/project2`; standard library only). It reads `BASE_URL` and `API_KEY` from session environment variables. The key is typed at a `Read-Host` prompt and removed afterwards with `Remove-Item Env:API_KEY`; it is never stored in a file.
- **Target:** `https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io` (image `fde-api:v4`).
- **Result:** 8 of 8 checks passed, run twice on 2026-12-16 (20:54 and 20:57).
  - `/health` returns 200 and reports `database: up` (warm call 0.04 s to 0.06 s).
  - `/records` returns 401 without a key and 401 with a wrong key.
  - `/records?limit=5` with the key returns 200 and `total` is 85684, equal to the cloud and local `records` count.
  - `/quality-report` with the key returns 200.
- **Cold start:** 24.4 s for `/health` after 10 minutes idle (measured with `curl.exe -w "%{time_total}"` at about 21:10); a second reading after the S2 restart was 23.5 s. The app scales to zero (min replicas 0), so the first request after about 5 idle minutes starts a replica. A run 3 minutes after the first was still warm (0.1 s), so do not measure sooner than 10 minutes.
- **README:** added a "Deployed URL" section with the base URL, the health route, the auth note, the smoke test command and the cold-start figure. No key.
- **Git:** branch `week7-azure-deploy`, not pushed. Commit `6ef51f5` holds the D1 to D4 code and notes; commit `83237ed` holds the smoke test and README (both in `week6/project2`). The `week7/project2` copy is committed separately. Before committing, a grep of the staged diff for password, secret and key showed names only.
- **Mistakes caught before the commit:**
  - Stray text pasted into `app/main.py` (reply text starting with `###`); removed and the commit amended before any push. Check every pasted block for markdown or reply text before saving it into a code file.
  - `Set-Content -Encoding utf8` added a byte-order mark to the README; reverted. Use `Add-Content`, or `[System.IO.File]::WriteAllText` with a no-BOM encoding.
  - The README append was skipped once, so the first commit held only the script; fixed with `git commit --amend` before any push.
  - Command text and reply text were pasted into this notes file; replaced with a clean copy. Run commands in the terminal, and never paste them into a notes file.
- **Still open:**
  - The commit author address is a personal email; decide on a no-reply address before the repository goes public (G2).
  - The cold start of about 24 s is the cost of scale-to-zero; decide in S3 whether to keep min replicas at 0.
  - `/quality-report` has only been tested with a key; add a no-key check to the script if wanted.

## Secrets & Rotation (S2 — 2026-12-17)
- **Scan:** `git grep -I -n -i -E "password|secret|api[_-]?key"` over tracked and untracked files returns names, placeholders and docs only. `.env` is git-ignored (`week7/project2/.gitignore`, line 1). Pathspecs are relative to the current folder, so use `-- ":/week7"` to scan from the repo root.
- **Container App secrets:** `db-password` and `api-key`. `POSTGRES_PASSWORD` and `API_KEY` reference them with `secretref`; no other variable holds a secret. Key Vault (`kv-fde-week7-srb`) is not used; app secrets are the accepted cut line.
- **API key rotation drill:** generated a 32-byte hex key in the session, ran `az containerapp secret set` and forced a new revision with `az containerapp update --image`. With the old key the smoke test passed 5 of 8 (401 on `/records` and `/quality-report`); with the new key it passed 8 of 8. The new key is not stored anywhere; rotate again when CI needs one.
- **db-password rotation (2026-12-17 11:34):** generated a random value in the session, ran `ALTER ROLE app_user WITH PASSWORD` as `pgadmin` through the `postgres:16` image (no local `psql`), then `az containerapp secret set` and `az containerapp update --image` for a new revision. `/health` returned 200 with `database: up`. Order matters: change the role first, then the secret. The new value is not stored anywhere; a seed run from the laptop would need another rotation.
- **Why the db-password was rotated:** a failing pytest run printed the `app_user` password of the local test database, which may have matched the Azure one. Use `pytest --tb=line` and never paste raw test output.
- **Tooling:** `psql` is not installed on this laptop; use `docker run --rm -e PGPASSWORD postgres:16 psql "host=... sslmode=require"`.
- **Tests:** 9 of 13 pass locally. The 4 database tests need a Postgres host named `db` (the Compose network); CI will need a Postgres service container (G1).
- **Data files:** `week6/project2` tracks `data/loaded.csv` (6.6 MB) and `seed/latest.md`; `week7/project2` ignores `data/` and `seed/` to avoid storing the same file twice.

## CI with GitHub Actions (G1 — 2026-12-17)
- **Workflow:** `.github/workflows/ci.yml` at the repository root. The repository holds several weeks, so each job sets `working-directory: week7/project2`.
- **Job `test`:** Python 3.12 (the image uses `python:3.12-slim`), a Postgres 16 service container with a CI-only throwaway password (not a real secret), schema and views from `sql/`, data and the quality report from `week6/project2/data` and `week6/project2/seed` (the week 7 folder ignores them), then `pytest`. Dependencies come from `requirements-dev.txt`.
- **Job `build-image`:** runs only if `test` passes; builds the Docker image without pushing and checks that the container user is not root.
- **Guardrails in the workflow:** read-only permissions (`contents: read`), actions pinned to major tags (`checkout@v4`, `setup-python@v5`), a check that fails on stray markdown in Python files, and a compile check.
- **Result:** run #1 on the branch passed in 1 min 31 s; PR #20 merged into `main`; the README badge on `main` shows passing.
- **Public repository:** everything pushed is visible, so no secrets in files or logs. For a deploy workflow (G3) use OIDC with no stored secrets and limit trust to `main`.

## Blocking bad merges (G2 — 2026-12-17)
- **Ruleset `protect-main`:** pull request required, required checks `test` and `build-image`, force pushes blocked, empty bypass list. A direct push to `main` was rejected with `GH013` ("Changes must be made through a pull request" and "2 of 2 required status checks are expected").
- **Drill (PR #21):** a broken `COPY` in the Dockerfile turned `build-image` red and the required check blocked the merge; a deliberately failing test turned `test` red (exit code 1) and `build-image` was skipped; reverting both turned everything green. Squash merged as `5cacaf3`; the net change is only the `ci.yml` fix.
- **Trap found:** with a `paths` filter on `pull_request`, a PR that only changes notes never starts the required checks and can never merge. Removed the filter from `pull_request`.
- **Mistake caught:** the first "break the test" commit held only the `ci.yml` change because the test edit was never made, so `test` stayed green. Found with `git show --stat`; check what a commit contains before trusting its message.
- **Working rule from now on:** every change to `main`, even notes, goes through a branch and a pull request.

## M1 - Logs and Application Insights (Fri 18 Dec 2026)

### What I set up
- Console logs: `az containerapp logs show --name ca-fde-week7 --resource-group rg-fde-week7 --type console --tail 30`
- Log Analytics workspace `workspace-rgfdeweek79ZIv`, table `ContainerAppConsoleLogs_CL` (columns `ContainerAppName_s`, `Log_s`). Query the workspace with `az monitor log-analytics query --workspace <customerId> --analytics-query "..."`.
- One log line per request from `app/observability.py`: `request method=GET path=/records status=200 duration_ms=18.1`. It records the path only, never the query string, headers or the key.
- Application Insights `appi-fde-week7` (workspace-based). The connection string is the app secret `appinsights-connection-string`, used as `APPLICATIONINSIGHTS_CONNECTION_STRING=secretref:...`. The app calls `configure_azure_monitor()` only when that variable is set.
- Daily cap on the workspace: 0.1 GB a day.
- Deployed as image `fde-api:v5` (main `b59042b`, PR #22), revision `ca-fde-week7--0000007`.

### Evidence
- After rotating the API key I ran `scripts/smoke_test.py` 4 times, 5 seconds apart: 8/8 passed each time (24 requests), plus one health check.
- All 25 requests were found in the `AppRequests` table: GET /health 200 x9, GET /records 401 x8, GET /records 200 x4, GET /quality-report 200 x4. Two extra GET / 404 rows are platform probes.
- Durations agree with the console lines to within about 1-2 ms (401 about 1 ms, /health 6-9 ms, /records 200 16-19 ms, /quality-report 36-40 ms).
- No log line contains the key or a password. The only match for "password" is the old D4 error line, which holds no value.

### Things to remember
- `az monitor app-insights query` returned nothing, while the same data was in the workspace. Use `az monitor log-analytics query` against `AppRequests` as the check.
- The Azure Monitor distro samples at about 5 traces a second by default. Pace test traffic, or requests found can be lower than requests sent.
- The smoke test needs `BASE_URL` and `API_KEY` set in the shell. Clear `API_KEY` afterwards.
- Application Insights timestamps mark the start of a request and console lines mark the end, so match by status and duration, not by exact time.

