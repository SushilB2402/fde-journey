from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class IngestSummary:
    file_hash: str
    skipped_duplicate_file: bool
    valid_rows: int
    rejected_rows: list[dict[str, Any]]
    upserted_orders: int


def _ensure_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ingested_files (
            file_hash TEXT PRIMARY KEY,
            filename TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            source TEXT NOT NULL,
            order_id TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            PRIMARY KEY (source, order_id)
        )
        """
    )


def _parse_iso(ts: str) -> datetime | None:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def ingest_csv_to_sqlite(csv_path: Path, db_path: Path, rejects_path: Path | None = None) -> IngestSummary:
    raw_bytes = csv_path.read_bytes()
    file_hash = hashlib.sha256(raw_bytes).hexdigest()

    conn = sqlite3.connect(db_path)
    try:
        _ensure_tables(conn)
        already = conn.execute(
            "SELECT 1 FROM ingested_files WHERE file_hash = ?",
            (file_hash,),
        ).fetchone()
        if already:
            return IngestSummary(
                file_hash=file_hash,
                skipped_duplicate_file=True,
                valid_rows=0,
                rejected_rows=[],
                upserted_orders=0,
            )

        valid_count = 0
        upserted_count = 0
        rejected: list[dict[str, Any]] = []

        with conn:
            with csv_path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                for row_num, row in enumerate(reader, start=2):
                    source = (row.get("source") or "till").strip()
                    order_id = (row.get("order_id") or "").strip()
                    updated_at = (row.get("updated_at") or "").strip()
                    payload_raw = (row.get("payload") or "").strip()

                    reasons: list[str] = []
                    if not order_id:
                        reasons.append("missing_order_id")
                    parsed_dt = _parse_iso(updated_at)
                    if parsed_dt is None:
                        reasons.append("invalid_updated_at")

                    if reasons:
                        rejected.append({"row": row_num, "reasons": reasons, "order_id": order_id})
                        continue

                    valid_count += 1
                    existing = conn.execute(
                        "SELECT updated_at FROM orders WHERE source = ? AND order_id = ?",
                        (source, order_id),
                    ).fetchone()

                    payload_json = json.dumps({"raw_payload": payload_raw, "recipient": (row.get("recipient") or "").strip()})
                    if existing is None:
                        conn.execute(
                            "INSERT INTO orders (source, order_id, updated_at, payload_json) VALUES (?, ?, ?, ?)",
                            (source, order_id, updated_at, payload_json),
                        )
                        upserted_count += 1
                    else:
                        existing_dt = _parse_iso(existing[0])
                        if existing_dt is None or parsed_dt >= existing_dt:
                            conn.execute(
                                "UPDATE orders SET updated_at = ?, payload_json = ? WHERE source = ? AND order_id = ?",
                                (updated_at, payload_json, source, order_id),
                            )
                            upserted_count += 1

            conn.execute(
                "INSERT INTO ingested_files (file_hash, filename) VALUES (?, ?)",
                (file_hash, csv_path.name),
            )

        if rejects_path is not None:
            rejects_path.write_text(json.dumps(rejected, indent=2) + "\n", encoding="utf-8")

        return IngestSummary(
            file_hash=file_hash,
            skipped_duplicate_file=False,
            valid_rows=valid_count,
            rejected_rows=rejected,
            upserted_orders=upserted_count,
        )
    finally:
        conn.close()
