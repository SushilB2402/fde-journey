import os
from pathlib import Path

from sqlalchemy import create_engine, text

from app.config import settings
from load import load_csv_to_db
from load_quality import load_quality_report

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
    sql_text = sql_path.read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in sql_text.split(";") if stmt.strip()]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


def run_seed() -> None:
    db_url = _resolve_db_url()
    engine = create_engine(db_url, future=True)

    print("Applying schema...")
    _run_sql_file(engine, SCHEMA_PATH)

    seed_csv = os.getenv("SEED_DATA_PATH")
    if seed_csv and Path(seed_csv).exists():
        run_id = os.getenv("SEED_RUN_ID", "docker_seed")
        print(f"Loading seed records from {seed_csv} (run_id={run_id})...")
        load_csv_to_db(
            csv_path=Path(seed_csv),
            db_url=db_url,
            run_id=run_id,
        )
    else:
        print("No SEED_DATA_PATH file found; skipping CSV record load.")

    seed_report = os.getenv("SEED_REPORT_PATH")
    if seed_report and Path(seed_report).exists():
        run_id = os.getenv("SEED_QUALITY_RUN_ID")
        print(f"Loading quality report from {seed_report}...")
        load_quality_report(
            report_path=Path(seed_report),
            db_url=db_url,
            run_id=run_id,
        )
    else:
        print("No SEED_REPORT_PATH file found; skipping quality report load.")

    print("Applying views...")
    _run_sql_file(engine, VIEWS_PATH)
    print("Seed completed successfully.")


if __name__ == "__main__":
    run_seed()
