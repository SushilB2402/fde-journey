import hashlib
import hmac
import json
import os
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request

from sftp_ingest import _ensure_tables, _parse_iso

TOLERANCE_SECONDS = 300
SOURCE = "web"

app = FastAPI()


def get_conn(db_path: Path | str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or os.environ.get("WEEK9_DB_PATH", "orders.db"))
    _ensure_tables(conn)
    conn.execute("CREATE TABLE IF NOT EXISTS processed_events (event_id TEXT PRIMARY KEY)")
    return conn


def is_genuine(secret: bytes, timestamp: str, signature: str, body: bytes) -> bool:
    if not (timestamp.isascii() and timestamp.isdigit() and len(timestamp) <= 12):
        return False
    if abs(time.time() - int(timestamp)) > TOLERANCE_SECONDS:
        return False
    signed = timestamp.encode() + b"." + body
    expected = hmac.new(secret, signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.encode())


def as_time(text: str) -> datetime | None:
    parsed = _parse_iso(text)
    if parsed is not None and parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def parse_event(body: bytes) -> dict:
    try:
        event = json.loads(body)
        texts = [event["event_id"], event["order_id"], event["updated_at"]]
        payload = event["payload"]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(status_code=400, detail="invalid event")
    if not all(isinstance(text, str) and text for text in texts):
        raise HTTPException(status_code=400, detail="invalid event")
    if not isinstance(payload, dict) or as_time(event["updated_at"]) is None:
        raise HTTPException(status_code=400, detail="invalid event")
    return event


def save_event(event: dict) -> str:
    order_id = event["order_id"]
    updated_at = event["updated_at"]
    payload_json = json.dumps(event["payload"])
    with closing(get_conn()) as conn, conn:
        first_time = conn.execute(
            "INSERT OR IGNORE INTO processed_events (event_id) VALUES (?)",
            (event["event_id"],),
        ).rowcount
        if not first_time:
            return "duplicate_ignored"
        existing = conn.execute(
            "SELECT updated_at FROM orders WHERE source = ? AND order_id = ?",
            (SOURCE, order_id),
        ).fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO orders (source, order_id, updated_at, payload_json) VALUES (?, ?, ?, ?)",
                (SOURCE, order_id, updated_at, payload_json),
            )
        elif as_time(updated_at) >= as_time(existing[0]):
            conn.execute(
                "UPDATE orders SET updated_at = ?, payload_json = ? WHERE source = ? AND order_id = ?",
                (updated_at, payload_json, SOURCE, order_id),
            )
        else:
            return "stale_ignored"
    return "accepted"


@app.post("/webhooks/orders")
async def receive_order(request: Request):
    body = await request.body()
    secret = os.environ["WEBHOOK_SECRET"].encode()
    timestamp = request.headers.get("X-Signature-Timestamp", "")
    signature = request.headers.get("X-Signature-HMAC-SHA256", "")
    if not is_genuine(secret, timestamp, signature, body):
        raise HTTPException(status_code=400, detail="invalid signature")
    return {"status": save_event(parse_event(body))}
