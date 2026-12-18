# Week 7 M2 — Failure Drills

Target app: `ca-fde-week7` (`rg-fde-week7`, `uksouth`)
Base URL: `https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io`
Known-good image: `acrfdew7srb.azurecr.io/fde-api:v5`
Postgres server: `pg-fde-week7-srb`
Log Analytics workspace ID: `83e48af1-cb25-44e6-8089-db98d5b7dab1`
Application Insights: `appi-fde-week7`

## Planned Drills

- **Drill A — Wrong database password in secret:** Update `db-password` on `ca-fde-week7` to an invalid dummy value and force a new revision.
- **Drill B — Database server stopped:** Stop `pg-fde-week7-srb` with `az postgres flexible-server stop` and observe API/probe behaviour and recovery time on restart.
- **Drill C — Missing container image tag:** Update `ca-fde-week7` to `acrfdew7srb.azurecr.io/fde-api:does-not-exist` and verify the failed revision reason and traffic routing.

---

## Drill A — Wrong Database Password in Secret
- **Start / Time to diagnose:** 2026-12-18T14:25:35Z (~2–3 min to confirm root cause)
- **Symptom (HTTP status / response):**
  - `GET /health` → `503 Service Unavailable` (`{"status":"degraded","database":"down"}`)
  - `GET /records?limit=5` (with valid `X-API-Key`) → `500 Internal Server Error`
- **Evidence (where I looked):**
  - `az containerapp logs show --type console`: Caught `sqlalchemy.exc.OperationalError: (psycopg.OperationalError) connection failed: connection to server at "20.68.1.74", port 5432 failed: FATAL:  password authentication failed for user "app_user"`.
  - Log Analytics (`ContainerAppConsoleLogs_CL` / `AppRequests`): Showed the same `OperationalError` line plus `GET /health` `503` (`2070 ms`) and `GET /records` `500` (`2063 ms`), compared to `82 ms` baseline.
  - Application Insights **Failures** view (portal): Overall 3 failed operations out of 5 requests (plus 2 `404` probes); top response codes `404` (2), `500` (2), `503` (2); `GET /health` (1 failed / 3 total), `GET /records` (1 failed / 1 total); top exception `OperationalError` (1).
  - `az containerapp revision list`: `ca-fde-week7--drilla` was `Active=True`, `Health=Healthy`, `Provisioning=Provisioned`, holding `100%` traffic.
- **Root cause:** Wrong password in the `db-password` Container App secret mounted by revision `ca-fde-week7--drilla`.
- **Fix & restore verification:** Restored the original `db-password` secret, forced new revision `ca-fde-week7--drillafix`, and verified `GET /health` returned `200 OK` (`{"status":"ok","database":"up"}`) at `2026-12-18T14:30:40Z`.

## Drill B — Database Server Stopped
- **Stop timestamp / Start timestamp / Recovery duration:** Stopped at `2026-12-18T14:52:56Z`; started and recovered to `Ready` + `200 OK` in `124.2s` (`2026-12-18T15:01:40Z`).
- **Symptom (HTTP status / response):**
  - `GET /health` → `503 Service Unavailable` (`{"status":"degraded","database":"down"}`) after ~130 s (`duration_ms=130013.9`).
  - `GET /records?limit=5` → Timed out/stalled waiting on DB connectivity (no client `--max-time` set).
- **Evidence (where I looked):**
  - `az postgres flexible-server show --query state`: `Stopped` during drill, `Ready` after start.
  - `az containerapp logs show --type console`: Showed `request method=GET path=/health status=503 duration_ms=130013.9` on revision `ca-fde-week7--drillafix` (no `password authentication failed` error, contrasting with Drill A).
  - Log Analytics (`ContainerAppConsoleLogs_CL`): Matched the `503` `duration_ms=130013.9` entry.
- **Root cause:** `pg-fde-week7-srb` was stopped, causing connection/timeout failures on DB-backed probes and queries.
- **Fix & restore verification:** Started `pg-fde-week7-srb` (`Ready`), verified `GET /health` returned `200 OK` (`{"status":"ok","database":"up"}`) at `2026-12-18T15:01:40Z` (`124.2s` elapsed).

## Drill C — Non-Existent Image Tag
- **Symptom / update command output:** `az containerapp update` succeeded (`provisioningState: Succeeded`) with `latestReadyRevisionName: ca-fde-week7--drillafix` and `latestRevisionName: ca-fde-week7--drillc` (`15:04:13Z`).
- **Evidence (where I looked):**
  - `az containerapp revision list`: `ca-fde-week7--drillc` showed `Active=True`, `Health=None`, `Provisioned`, `Traffic=100` (summary field), while `ca-fde-week7--drillafix` remained `Active=True`, `Health=Healthy`, `Provisioned`, `Traffic=0`.
  - `az containerapp logs show --type system` & Log Analytics (`ContainerAppSystemLogs_CL`): Showed `RevisionCreation`, `AssigningReplica`, and then `Setting traffic weight of '100%' for revision 'ca-fde-week7--drillafix'` / `RollingRevisionCompleted`; no explicit image-pull error event appeared in the captured window.
  - Traffic check: `GET /health` continued returning `200 OK` (`{"status":"ok","database":"up"}`) at `2026-12-18T15:04:37Z`.
- **Root cause:** Requested image tag `acrfdew7srb.azurecr.io/fde-api:does-not-exist` does not exist, preventing `ca-fde-week7--drillc` from becoming healthy.
- **Fix & restore verification:** Restored `acrfdew7srb.azurecr.io/fde-api:v5` via new revision `ca-fde-week7--m2good` and verified with `smoke_test.py`.