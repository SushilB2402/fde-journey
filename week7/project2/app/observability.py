"""Request logging and optional Azure Monitor telemetry (Week 7, M1).

Logging rules: one line per request with method, path, status and duration only.
Never log headers, query strings, request bodies, the API key, the database
password or a connection string.
"""
import logging
import os
import sys
import time

from fastapi import FastAPI, Request

request_logger = logging.getLogger("app.request")


def _configure_request_logger() -> None:
    """Send request lines to standard output, where Container Apps collects them."""
    if request_logger.handlers:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    request_logger.addHandler(handler)
    request_logger.setLevel(logging.INFO)
    request_logger.propagate = False


def configure_telemetry() -> bool:
    """Start Azure Monitor only when a connection string is set.

    Call this before the FastAPI app is created so requests are traced
    automatically. Local runs and tests have no connection string, so nothing
    is sent from them.
    """
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    if not connection_string:
        return False
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor(connection_string=connection_string)
    return True


def install_request_logging(app: FastAPI) -> None:
    """Log one line per request: method, path (no query string), status, milliseconds."""
    _configure_request_logger()

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            request_logger.info(
                "request method=%s path=%s status=%s duration_ms=%.1f",
                request.method,
                request.url.path,
                status_code,
                duration_ms,
            )
