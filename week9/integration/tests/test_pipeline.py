from __future__ import annotations

import hashlib
import hmac
import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from app import app, get_conn
from flaky_sender import build_flaky_batch, sign_payload
from sftp_ingest import ingest_csv_to_sqlite


def _headers(body: bytes, secret: str, ts: int | None = None) -> dict[str, str]:
    ts_str, sig = sign_payload(body, secret, timestamp=ts)
    return {"X-Signature-Timestamp": ts_str, "X-Signature-HMAC-SHA256": sig}


def test_webhook_signature_and_replay_idempotency(tmp_path: Path, monkeypatch):
    db_path = tmp_path / "orders.db"
    secret = "test-secret-key"
    monkeypatch.setenv("WEEK9_DB_PATH", str(db_path))
    monkeypatch.setenv("WEBHOOK_SECRET", secret)

    client = TestClient(app)
    payload = {"event_id": "evt-1", "order_id": "WEB-1", "updated_at": "2026-12-23T12:00:00Z", "payload": {"total": 20}}
    body = json.dumps(payload).encode("utf-8")

    # Missing header -> 400
    assert client.post("/webhooks/orders", content=body).status_code == 400

    # Stale timestamp -> 400
    stale_headers = _headers(body, secret, ts=int(time.time()) - 600)
    assert client.post("/webhooks/orders", content=body, headers=stale_headers).status_code == 400

    # Tampered body -> 400
    valid_headers = _headers(body, secret)
    assert client.post("/webhooks/orders", content=body + b" ", headers=valid_headers).status_code == 400

    # Valid signature -> 200
    res1 = client.post("/webhooks/orders", content=body, headers=valid_headers)
    assert res1.status_code == 200
    assert res1.json()["status"] == "accepted"

    # Replay -> 200, ignored, row count stays 1
    res2 = client.post("/webhooks/orders", content=body, headers=valid_headers)
    assert res2.status_code == 200
    assert res2.json()["status"] == "duplicate_ignored"

    conn = get_conn(db_path)
    count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    conn.close()
    assert count == 1


def test_sftp_csv_ingest_quarantines_and_dedups_file(tmp_path: Path):
    sample = Path(__file__).resolve().parents[1] / "sample_data" / "records.csv"
    db_path = tmp_path / "orders.db"
    rejects_path = tmp_path / "rejects.json"

    first = ingest_csv_to_sqlite(sample, db_path, rejects_path)
    assert first.skipped_duplicate_file is False
    assert first.valid_rows == 2
    assert len(first.rejected_rows) == 2

    second = ingest_csv_to_sqlite(sample, db_path, rejects_path)
    assert second.skipped_duplicate_file is True

    conn = sqlite3_count = __import__("sqlite3").connect(db_path)
    rows = conn.execute("SELECT order_id, updated_at FROM orders").fetchall()
    conn.close()
    assert rows == [("ORD-101", "2026-12-23T08:00:00Z")]


def test_flaky_batch_has_50_unique_orders():
    batch = build_flaky_batch(total_orders=50, seed=42)
    unique_ids = {item["order_id"] for item in batch}
    assert len(unique_ids) == 50
