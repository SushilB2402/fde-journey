import os
from pathlib import Path
import subprocess
import sys

from sqlalchemy import create_engine, text

from app.config import settings

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "sql" / "01_schema.sql"
VIEWS_PATH = BASE_DIR / "sql" / "02_views.sql"


def _resolve_db_url() -> str:
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    host = os.getenv("POSTGRES_HOST", settings.postgres_host)
    port = os.getenv("POSTGRES_PORT", str(settings.postgres_port))
    db = os.getenv("POSTGRES_DB", settings.postgres_db)
    user = os.getenv("POSTGRES_USER", settings.postgres_user)
    password = os.getenv("POSTGRES_PASSWORD", settings.postgres_password.get_secret_value())
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db}"


def _run_sql_file(engine, sql_path: Path) -> None:
    if not sql_path.exists():
        raise FileNotFoundError(f"SQL file not found: {sql_path}")
    sql_text = sql_path.read_text(encoding="utf-8-sig")
    statements = [
        stmt.lstrip("\ufeff").strip()
        for stmt in sql_text.split(";")
        if stmt.lstrip("\ufeff").strip()
    ]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


def _invoke_script(script_name: str, args: list[str], env: dict[str, str]) -> None:
    script_path = BASE_DIR / script_name
    subprocess.run(
        [sys.executable, str(script_path), *args],
        cwd=str(BASE_DIR),
        env=env,
        check=True,
    )


def run_seed() -> None:
    db_url = _resolve_db_url()
    engine = create_engine(db_url, future=True)

    print("Applying schema...")
    _run_sql_file(engine, SCHEMA_PATH)

    child_env = os.environ.copy()
    child_env["DATABASE_URL"] = db_url

    seed_csv = os.getenv("SEED_DATA_PATH", "/app/data/loaded.csv").strip()
    if seed_csv:
        csv_path = Path(seed_csv)
        if csv_path.exists():
            run_id = os.getenv("SEED_RUN_ID", "docker_seed")
            print(f"Loading seed records from {csv_path} (run_id={run_id})...")
            _invoke_script("load.py", [str(csv_path), "--run-id", run_id], child_env)
        else:
            print(f"Warning: seed CSV file not found at '{csv_path}'; skipping record load.")
    else:
        print("SEED_DATA_PATH not set; skipping record load.")

    seed_report = os.getenv("SEED_REPORT_PATH", "/app/seed/latest.md").strip()
    if seed_report:
        report_path = Path(seed_report)
        if report_path.exists():
            print(f"Loading quality report from {report_path}...")
            _invoke_script("load_quality.py", [str(report_path)], child_env)
        else:
            print(f"Warning: seed report file not found at '{report_path}'; skipping quality report load.")
    else:
        print("SEED_REPORT_PATH not set; skipping quality report load.")

    print("Applying views...")
    _run_sql_file(engine, VIEWS_PATH)
    print("Seed completed successfully.")


if __name__ == "__main__":
    try:
        run_seed()
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        sys.exit(f"error: {exc}")