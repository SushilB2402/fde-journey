import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
from sqlalchemy import create_engine, text

from dotenv import load_dotenv
load_dotenv()

REQUIRED_COLUMNS = {
    "source",
    "source_row",
    "practice_code",
    "practice_name",
    "postcode",
    "status",
    "patient_count",
    "quantity",
    "actual_cost",
    "snomed_code",
}


def validate_csv_columns(csv_path: Path) -> None:
    header_df = pd.read_csv(
        csv_path,
        nrows=0,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )
    present = set(header_df.columns)
    missing = sorted(REQUIRED_COLUMNS - present)
    if missing:
        raise ValueError(
            f"CSV '{csv_path}' is missing required columns: {', '.join(missing)}. "
            "Check that you passed the cleaned Week 5 loaded CSV rather than a raw source file."
        )


def clean_str(val):
    if val is None or pd.isna(val):
        return None
    s = str(val).strip()
    return s if s else None


def clean_int(val):
    if val is None or pd.isna(val):
        return None
    if isinstance(val, float) and not math.isfinite(val):
        return None
    s = str(val).strip()
    if not s or s.lower() == "nan":
        return None
    try:
        num = float(s)
    except ValueError:
        return None
    if not math.isfinite(num) or not num.is_integer():
        return None
    return int(num)


def clean_num(val):
    if val is None or pd.isna(val):
        return None
    if isinstance(val, float) and not math.isfinite(val):
        return None
    s = str(val).strip()
    if not s or s.lower() == "nan":
        return None
    try:
        num = float(s)
    except ValueError:
        return None
    return round(num, 2) if math.isfinite(num) else None


def get_db_url(db_name: str | None = None) -> str:
    env_db = os.getenv("POSTGRES_DB")
    target_db = db_name or env_db

    user = os.getenv("POSTGRES_USER", "app_user")
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise SystemExit("POSTGRES_PASSWORD is not set; put it in .env")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")

    # If POSTGRES_DB or an explicit db_name is set, honor it over a generic DATABASE_URL
    if target_db:
        return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{target_db}"

    url = os.getenv("DATABASE_URL")
    if url:
        return url

    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/project2_db"


def describe_target_db(db_url: str) -> str:
    parsed = urlparse(db_url.replace("postgresql+psycopg://", "postgresql://", 1))
    db = parsed.path.lstrip("/") or "<unknown>"
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    return f"db={db} host={host} port={port}"


def load_csv_in_chunks(
    csv_path: Path,
    chunksize: int = 5000,
    run_id: str | None = None,
    db_name: str | None = None,
):
    csv_path = Path(csv_path)
    validate_csv_columns(csv_path)

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    if run_id is None:
        run_id = f"run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"

    db_url = get_db_url(db_name=db_name)
    print(f"Starting load run_id={run_id} csv={csv_path} target=({describe_target_db(db_url)})")
    engine = create_engine(db_url, future=True)

    upsert_sql = text("""
        INSERT INTO records (
            source,
            source_row,
            practice_code,
            practice_name,
            postcode,
            status,
            patient_count,
            quantity,
            actual_cost,
            snomed_code,
            updated_at
        )
        VALUES (
            :source,
            :source_row,
            :practice_code,
            :practice_name,
            :postcode,
            :status,
            :patient_count,
            :quantity,
            :actual_cost,
            :snomed_code,
            now()
        )
        ON CONFLICT (source, source_row) DO UPDATE
        SET
            practice_code = EXCLUDED.practice_code,
            practice_name = EXCLUDED.practice_name,
            postcode = EXCLUDED.postcode,
            status = EXCLUDED.status,
            patient_count = EXCLUDED.patient_count,
            quantity = EXCLUDED.quantity,
            actual_cost = EXCLUDED.actual_cost,
            snomed_code = EXCLUDED.snomed_code,
            updated_at = now()
    """)

    clear_rejected_sql = text("""
        DELETE FROM rejected_records
        WHERE source = :source
          AND source_row = :source_row
    """)

    reject_sql = text("""
        INSERT INTO rejected_records (
            source,
            source_row,
            reason,
            raw_record,
            rejected_at
        )
        VALUES (
            :source,
            :source_row,
            :reason,
            CAST(:raw_record AS jsonb),
            now()
        )
        ON CONFLICT (source, source_row) DO UPDATE
        SET
            reason = EXCLUDED.reason,
            raw_record = EXCLUDED.raw_record,
            rejected_at = now()
    """)

    quality_sql = text("""
        INSERT INTO quality_results (
            run_id,
            rule_id,
            severity,
            status,
            failed_count,
            total_count,
            checked_at
        )
        VALUES (
            :run_id,
            :rule_id,
            :severity,
            :status,
            :failed_count,
            :total_count,
            now()
        )
        ON CONFLICT (run_id, rule_id) DO UPDATE
        SET severity = EXCLUDED.severity,
            status = EXCLUDED.status,
            failed_count = EXCLUDED.failed_count,
            total_count = EXCLUDED.total_count,
            checked_at = now()
    """)

    total_rows_processed = 0
    skipped_count = 0
    missing_cost_count = 0
    epd_rows = 0
    epd_missing_cost = 0
    chunk_num = 0

    for chunk in pd.read_csv(
        csv_path,
        chunksize=chunksize,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    ):
        chunk_num += 1
        rows_to_insert = []
        rows_to_reject = []

        for idx, r in chunk.iterrows():
            src = clean_str(r.get("source"))
            src_row = clean_int(r.get("source_row"))
            prac_code = clean_str(r.get("practice_code"))

            reasons = []
            if src is None:
                reasons.append("missing_source")
            if src_row is None:
                reasons.append("invalid_or_missing_source_row")
            if prac_code is None:
                reasons.append("missing_practice_code")

            if reasons:
                skipped_count += 1
                fallback_row = src_row if src_row is not None else -(chunk_num * 100000 + int(idx) + 1)
                rows_to_reject.append({
                    "source": src or "UNKNOWN",
                    "source_row": fallback_row,
                    "reason": "; ".join(reasons),
                    "raw_record": json.dumps(r.to_dict(), default=str),
                })
                continue

            cost = clean_num(r.get("actual_cost"))
            if src == "epd":
                epd_rows += 1
                if cost is None:
                    epd_missing_cost += 1
            if cost is None:
                missing_cost_count += 1

            rows_to_insert.append({
                "source": src,
                "source_row": src_row,
                "practice_code": prac_code,
                "practice_name": clean_str(r.get("practice_name")),
                "postcode": clean_str(r.get("postcode")),
                "status": clean_str(r.get("status")),
                "patient_count": clean_num(r.get("patient_count")),
                "quantity": clean_num(r.get("quantity")),
                "actual_cost": cost,
                "snomed_code": clean_str(r.get("snomed_code")),
            })

        with engine.begin() as conn:
            if rows_to_insert:
                conn.execute(upsert_sql, rows_to_insert)
                conn.execute(
                    clear_rejected_sql,
                    [{"source": row["source"], "source_row": row["source_row"]} for row in rows_to_insert],
                )
                total_rows_processed += len(rows_to_insert)
            if rows_to_reject:
                conn.execute(reject_sql, rows_to_reject)

        print(
            f"Chunk {chunk_num}: upserted {len(rows_to_insert)} rows, "
            f"skipped {len(rows_to_reject)} rows (running upserted: {total_rows_processed}, skipped: {skipped_count})"
        )

    status = "PASS" if epd_missing_cost == 0 else "WARN"
    with engine.begin() as conn:
        conn.execute(quality_sql, {
            "run_id": run_id,
            "rule_id": "RULE_EPD_NON_NULL_ACTUAL_COST",
            "severity": "ERROR",
            "status": status,
            "failed_count": epd_missing_cost,
            "total_count": epd_rows,
        })

        db_count = conn.execute(text("SELECT count(*) FROM records")).scalar_one()
        rej_count = conn.execute(text("SELECT count(*) FROM rejected_records")).scalar_one()

    print(
        f"Done. Processed={total_rows_processed}, Skipped={skipped_count}, "
        f"DB records count={db_count}, DB rejected_records count={rej_count}, missing actual_cost={missing_cost_count}"
    )


def parse_args():
    default_csv = Path(r"C:\Users\Sushil Bhosale\fde-journey\week5\data\out\loaded.csv")
    parser = argparse.ArgumentParser(description="Load CSV into PostgreSQL records with rejection tracking.")
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        default=default_csv,
        help="Path to input CSV file (defaults to week5 loaded.csv).",
    )
    parser.add_argument("--chunksize", type=int, default=5000, help="Rows per chunk.")
    parser.add_argument("--run-id", type=str, default="week6_p3_p4_load", help="Quality run identifier.")
    parser.add_argument("--db-name", type=str, default=None, help="Override target database name.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    try:
        load_csv_in_chunks(
            args.csv_path,
            chunksize=args.chunksize,
            run_id=args.run_id,
            db_name=args.db_name,
        )
    except ValueError as e:
        sys.exit(f"error: {e}")
        