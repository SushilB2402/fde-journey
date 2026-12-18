# Week 7 M3 — Troubleshooting Guide & End-to-End Runbook

Target app: `ca-fde-week7` (`rg-fde-week7`, `uksouth`)
Base URL: `https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io`
Known-good image: `acrfdew7srb.azurecr.io/fde-api:v5`
PostgreSQL server: `pg-fde-week7-srb`
Container registry: `acrfdew7srb.azurecr.io`
Log Analytics workspace ID: `83e48af1-cb25-44e6-8089-db98d5b7dab1`
Application Insights: `appi-fde-week7`

## Symptom-to-Cause Matrix

| Symptom / HTTP Status | Log / Portal Signal | Likely Root Cause | First Check | Fix / Recovery |
| :--- | :--- | :--- | :--- | :--- |
| `GET /health` `503`, `GET /records` `500` (fast fail, ~2 s) | `psycopg.OperationalError`: `FATAL: password authentication failed for user "app_user"` | Wrong `db-password` secret or DB credential mismatch | `az containerapp logs show --type console` & App Insights **Failures** | Restore `db-password` secret, deploy new revision (`--revision-suffix`), verify `200 OK` |
| `GET /health` `503` after ~130 s; `/records` stalls/times out | `duration_ms=130013.9`; no auth error | PostgreSQL Flexible Server stopped or unreachable | `az postgres flexible-server show --query state` | Start `pg-fde-week7-srb`, wait for `Ready`, re-check `/health` |
| New revision `Health=None`, live app stays `200 OK` | `RevisionCreation` + `Setting traffic weight of '100%'` to prior revision | Missing/bad ACR image tag or registry pull failure | `az containerapp revision list` & `ContainerAppSystemLogs_CL` | Redeploy known-good tag (`acrfdew7srb.azurecr.io/fde-api:v5`) |
| `GET /records` `401` | Rejected auth before DB query | Missing/wrong `X-API-Key` header or rotated `api-key` secret | Verify request header & Container App secret refs | Send valid key or update/reload `api-key` secret |
| First request ~20 s, warm ~0.05 s | Cold-start latency on scale-to-zero (`minReplicas=0`) | Normal Container Apps consumption wake-up | Compare first call vs subsequent `/health` calls | Expected for dev/lab; raise `minReplicas` if SLA requires zero cold start |
| Empty CLI App Insights query | `az monitor app-insights query` returns no rows | Ingestion lag or query-path mismatch | Query Log Analytics (`AppRequests`, `ContainerAppConsoleLogs_CL`) | Use workspace ID `83e48af1-cb25-44e6-8089-db98d5b7dab1` for CLI checks |

## Failure Mode Playbooks

### 1. Wrong Database Password (Drill A Contrast)
- **When it happens:** `db-password` secret is rotated/mistyped, or DB credentials drift.
- **Triage:**
  - Confirm `GET /health` returns `503` (`{"status":"degraded","database":"down"}`) and `GET /records` returns `500`.
  - Check console logs for `FATAL: password authentication failed for user "app_user"` and App Insights **Failures** (`OperationalError`).
- **Resolution:** Restore the valid `db-password` secret, run `az containerapp update` with a new `--revision-suffix`, and re-verify `/health`.

### 2. Database Server Stopped or Unreachable (Drill B Contrast)
- **When it happens:** `pg-fde-week7-srb` is stopped (note: Azure auto-starts stopped Flexible Servers after 7 days; storage billing continues).
- **Triage:**
  - Check server state with `az postgres flexible-server show --resource-group rg-fde-week7 --name pg-fde-week7-srb --query state -o tsv`.
  - Contrast with Drill A: no `password authentication failed` line; probes/queries hang until timeout (pass `--max-time` on `curl.exe` during incident checks).
- **Resolution:** Start the server (`az postgres flexible-server start`), wait for `Ready`, and verify `/health` returns `200 OK`.

### 3. Missing or Broken Container Image Tag (Drill C Contrast)
- **When it happens:** A deployment references a non-existent tag or fails image pull.
- **Triage:**
  - Inspect `az containerapp revision list` for `Health=None` on the new revision and verify whether traffic remains on the last-known-good revision.
  - Check `ContainerAppSystemLogs_CL` for revision and traffic events.
- **Resolution:** Update the app back to `acrfdew7srb.azurecr.io/fde-api:v5` with a new `--revision-suffix`.

### 4. Authentication & API Key Failures (`401`)
- **When it happens:** Missing/invalid `X-API-Key` header or out-of-sync `api-key` secret.
- **Triage:** Confirm `/health` is `200` (proving the service itself is up), then test `/records` with/without `X-API-Key`.
- **Resolution:** Fix client headers or rotate/update `api-key` and restart/re-revision the Container App.

### 5. Cold Starts & Telemetry Lag
- **Cold starts:** With `minReplicas=0`, expect ~20 s on the first request after idle; subsequent requests should drop to tens of milliseconds.
- **Telemetry lag:** Portal and Log Analytics tables (`AppRequests`, `ContainerAppConsoleLogs_CL`, `ContainerAppSystemLogs_CL`) can lag 1-3 minutes; prefer `az monitor log-analytics query` over `az monitor app-insights query` when CLI queries return empty.

## End-to-End Verification Runbook

Run from `week7\project2` in PowerShell (load `API_KEY` into session memory first; never print or commit secrets):

```powershell
$RG = "rg-fde-week7"
$APP = "ca-fde-week7"
$BASE_URL = "[https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io](https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io)"

# 1. Confirm active revision and 100% traffic on known-good image
az containerapp revision list --name $APP --resource-group$RG --query "[].{Name:name, Active:properties.active, Health:properties.healthState, Provisioning:properties.provisioningState, Traffic:properties.trafficWeight, Image:properties.template.containers[0].image}" -o table

# 2. Check /health endpoint
curl.exe -i "$BASE_URL/health"

# 3. Run smoke test suite (expects 8/8 checks to pass)
python scripts/smoke_test.py

# 4. Clear sensitive session variables
Remove-Item Env:API_KEY -ErrorAction SilentlyContinue