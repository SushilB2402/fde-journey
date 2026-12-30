import hashlib
import hmac
import sqlite3
import time
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app import app

SECRET = "test-only-secret"
URL = "/webhooks/orders"
BODY = (
    b'{"event_id":"evt-1","order_id":"WEB-1001",'
    b'"updated_at":"2026-12-29T12:00:00Z","payload":{"total_pence":1250}}'
)


@pytest.fixture
def db_file(tmp_path, monkeypatch):
    path = tmp_path / "orders.db"
    monkeypatch.setenv("WEEK9_DB_PATH", str(path))
    monkeypatch.setenv("WEBHOOK_SECRET", SECRET)
    return path


@pytest.fixture
def client(db_file):
    return TestClient(app)


def signed_headers(body, timestamp=None):
    timestamp = str(int(time.time()) if timestamp is None else timestamp)
    signature = hmac.new(
        SECRET.encode(), timestamp.encode() + b"." + body, hashlib.sha256
    ).hexdigest()
    return {"X-Signature-Timestamp": timestamp, "X-Signature-HMAC-SHA256": signature}


def stored_orders(path):
    if not path.exists():
        return []
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT order_id, updated_at FROM orders").fetchall()


def test_valid_signature_is_accepted(client, db_file):
    response = client.post(URL, content=BODY, headers=signed_headers(BODY))

    assert response.status_code == 200
    assert stored_orders(db_file) == [("WEB-1001", "2026-12-29T12:00:00Z")]


def test_tampered_body_is_rejected(client, db_file):
    tampered = BODY.replace(b"1250", b"1")

    response = client.post(URL, content=tampered, headers=signed_headers(BODY))

    assert response.status_code == 400
    assert stored_orders(db_file) == []


def test_stale_timestamp_is_rejected(client, db_file):
    headers = signed_headers(BODY, timestamp=int(time.time()) - 600)

    response = client.post(URL, content=BODY, headers=headers)

    assert response.status_code == 400
    assert stored_orders(db_file) == []


@pytest.mark.parametrize("missing", ["X-Signature-Timestamp", "X-Signature-HMAC-SHA256"])
def test_missing_header_is_rejected(client, db_file, missing):
    headers = signed_headers(BODY)
    del headers[missing]

    response = client.post(URL, content=BODY, headers=headers)

    assert response.status_code == 400
    assert stored_orders(db_file) == []
