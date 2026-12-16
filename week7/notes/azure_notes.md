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
- **Key Vault (globally unique):** `kv-fde-week7-srb`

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
- **Live Deployment:** `fde-api:v4` (digest `sha256:bc524f7a344976987e8d043b1bb4a342136688d1ed8f73eb85cd5708ac25f841`) on Azure Container App `ca-fde-week7` (latest active revision `ca-fde-week7--0000006`), URL `https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io`.
- **Secrets & Env Config:** Secret references `db-password` and `api-key` bound via `secretref`; SSL mode configured via `POSTGRES_SSLMODE=require` (`PGSSLMODE` removed). Scaling capped at 1 replica with scale-to-zero enabled.
- **Root Cause & Fix:**
  - Initial `503` responses on `/health` (`"database":"down"`) were caused by password authentication failure for `app_user` due to an outdated `db-password` secret on `ca-fde-week7`; updating `db-password` and forcing a new revision resolved connectivity (`200 OK`, `{"status":"ok","database":"up"}`, and `/records?limit=5` returning `total: 85684` with `X-API-Key`).
  - An intermediate `v3` image failed at startup due to a stray markdown fence line at line 230 of `app/main.py`, which was stripped and verified with `py_compile` before building `v4`.
- **Operational Lesson:** When `/health` reports `database: down`, inspect console/Log Analytics logs first before changing environment or SSL settings. `az containerapp exec` failing when a replica has scaled to zero is expected.
- **Networking & Auth Rotation:** PostgreSQL Flexible Server `pg-fde-week7-srb` firewall rules include the workstation IP rule (`FirewallIPAddress_2026-12-16_14-1-22`) and `AllowAzureServices`; `pgadmin` password rotation was completed via interactive prompt and verified via pgAdmin login (no secret values recorded).