# Week 6 Project 2: FastAPI and PostgreSQL stack

A small data service. A Postgres 16 database holds loaded EPD prescribing records and the Week 5 data quality results. A FastAPI app serves them behind an API key. Docker Compose runs everything.

## Quick start (Docker Compose)

Requirements: Docker Desktop (or Docker Engine with Compose v2) and Git.

1. Clone the repository and enter the project folder:

   ```bash
   git clone https://github.com/SushilB2402/fde-journey.git
   cd fde-journey/week6/project2
   ```

2. Create your `.env` from the example, then put real secrets in it. The file is git-ignored and must never be committed.

   ```powershell
   Copy-Item .env.example .env
   ```

   `.env.example` holds placeholders (`change...`). Replace both `POSTGRES_PASSWORD` and `API_KEY` with new random values. If you leave the placeholders in, anyone who reads the repository knows your API key. One way to make a key (PowerShell):

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   Save `.env` as plain ASCII or UTF-8 without a BOM. In Windows PowerShell 5, use `-Encoding ascii` when you write it from a script.

3. Build and start the stack:

   ```bash
   docker compose up --build -d
   ```

   Start-up order is: `db` becomes healthy, `seed` runs once (applies the schema, loads `data/loaded.csv` and `seed/latest.md`, applies the views), then `api` starts.

4. Check that it works (replace `YOUR_API_KEY` with the value from `.env`):

   ```bash
   curl http://localhost:8000/health
   curl -H "X-API-Key: YOUR_API_KEY" "http://localhost:8000/records?limit=5"
   curl -H "X-API-Key: YOUR_API_KEY" http://localhost:8000/quality-report
   ```

   In Windows PowerShell, `curl` is an alias for `Invoke-WebRequest` and does not accept `-H`. Use `curl.exe` instead of `curl`.

   Expected: `/health` returns 200, `/records` returns `total` 85684, and `/quality-report` returns `overall_status` PASS with 11 rules. A request without the key returns 401.

5. Interactive docs: open http://localhost:8000/docs, click **Authorize**, paste the key, and try the endpoints.

6. Stop the stack. Add `-v` to also delete the database volume and start from scratch:

   ```bash
   # stop, keep the data
   docker compose down
   # stop and delete the data
   docker compose down -v
   ```

## Endpoints

| Path | Auth | Purpose |
| --- | --- | --- |
| `GET /health` | none | Liveness check |
| `GET /records` | `X-API-Key` | Paged records, with `limit` and `offset` |
| `GET /quality-report` | `X-API-Key` | Latest result per quality rule |

## Configuration

All settings come from environment variables (see `.env.example`). `POSTGRES_PASSWORD` and `API_KEY` are required; Compose refuses to start without them.

## Running the scripts on your own machine

The Docker stack does all of this for you. To run `load.py`, `load_quality.py` or the tests from a local Python environment instead:

```bash
python -m venv .venv
pip install -r requirements.txt
```

In `.env`, `POSTGRES_HOST` is `db`, which only resolves inside Docker. From your own machine, override it for the session. Use 127.0.0.1, not localhost: on Windows localhost can try IPv6 first and every connection then stalls:

```powershell
$env:POSTGRES_HOST = "127.0.0.1"
python load.py data/loaded.csv --run-id my_run
python load_quality.py seed/latest.md --run-id my_run
Remove-Item Env:POSTGRES_HOST
```

`load.py` checks that the CSV has the required columns before it loads anything.

## Tests

The tests need a separate, loaded scratch database so they never touch real data:

The tests need a separate scratch database with the schema, views, data and quality report loaded, so they never touch real data. Create it once (the stack must be running):

```powershell
docker compose exec -T db psql -U app_user -d postgres -c "CREATE DATABASE project2_scratch_db"
Get-Content sql\01_schema.sql -Raw | docker compose exec -T db psql -U app_user -d project2_scratch_db -v ON_ERROR_STOP=1
Get-Content sql\02_views.sql -Raw | docker compose exec -T db psql -U app_user -d project2_scratch_db -v ON_ERROR_STOP=1
$env:POSTGRES_HOST = "127.0.0.1"
python load.py data/loaded.csv --run-id scratch --db-name project2_scratch_db
python load_quality.py seed/latest.md --db-name project2_scratch_db
Remove-Item Env:POSTGRES_HOST
```

Then run the tests:

```powershell
$env:POSTGRES_HOST = "127.0.0.1"
$env:TEST_POSTGRES_DB = "project2_scratch_db"
pytest
Remove-Item Env:POSTGRES_HOST, Env:TEST_POSTGRES_DB
```

## Security notes

- Never commit `.env`. Only `.env.example`, with placeholders, belongs in Git.
- If a key or password is ever printed or committed, rotate it.
- The database port is published on `127.0.0.1` only.

@'

## Deployed URL

The API runs on Azure Container Apps (UK South), backed by Azure Database for PostgreSQL.

- Base URL: https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io
- Health check: GET /health (no key needed)
- Data routes such as /records and /quality-report need the X-API-Key header. The key is held as a Container Apps secret and is not stored in this repo.
- Interactive docs: /docs

### Smoke test

The script checks /health, the 401 and 200 auth behaviour, the record count and /quality-report. Set the key at a prompt, never in a file:

    $env:BASE_URL = "https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io"
    $env:API_KEY = Read-Host "API key"
    python scripts/smoke_test.py
    Remove-Item Env:API_KEY

Last run: 8 of 8 checks passed on 2026-12-16.

### Cold start

The app scales to zero replicas when idle, to keep costs down. The first request after about 5 idle minutes starts a new replica and is slower. Measured cold start: 24.4 seconds. A warm request takes under 0.1 seconds.
'@ | Add-Content -Path .\README.md -Encoding utf8