import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.observability import configure_telemetry, install_request_logging, request_logger


class ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


def test_request_log_line_has_the_fields_and_no_secrets():
    app = FastAPI()

    @app.get("/ping")
    def ping():
        return {"ok": True}

    install_request_logging(app)
    handler = ListHandler()
    request_logger.addHandler(handler)
    try:
        resp = TestClient(app).get(
            "/ping?token=query-token-value", headers={"X-API-Key": "not-a-real-key"}
        )
    finally:
        request_logger.removeHandler(handler)

    assert resp.status_code == 200
    line = handler.messages[-1]
    assert "method=GET" in line
    assert "path=/ping" in line
    assert "status=200" in line
    assert "duration_ms=" in line
    assert "not-a-real-key" not in line
    assert "query-token-value" not in line


def test_telemetry_stays_off_without_a_connection_string(monkeypatch):
    monkeypatch.delenv("APPLICATIONINSIGHTS_CONNECTION_STRING", raising=False)
    assert configure_telemetry() is False
