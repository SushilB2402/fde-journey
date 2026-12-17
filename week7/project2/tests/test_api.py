from decimal import Decimal
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.db import get_db
from app.main import app


def _build_test_db_url() -> str:
    explicit = os.getenv("TEST_DATABASE_URL")
    if explicit:
        return explicit
    test_db_name = os.getenv("TEST_POSTGRES_DB", "project2_test_db")
    url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=test_db_name,
    )
    return url.render_as_string(hide_password=False)


@pytest.fixture()
def test_db_engine():
    engine = create_engine(_build_test_db_url(), future=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def client(test_db_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_db_engine, autoflush=False, autocommit=False, future=True
    )

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def valid_api_key() -> str:
    key = settings.api_key.get_secret_value().strip()
    assert key, "API_KEY must be configured in .env or environment for tests"
    return key


PROTECTED_ENDPOINTS = [
    "/records",
    "/records/1",
    "/quality-report",
]


@pytest.mark.parametrize("path", PROTECTED_ENDPOINTS)
def test_protected_routes_reject_missing_key_with_401(client: TestClient, path: str):
    resp = client.get(path)
    assert resp.status_code == 401


@pytest.mark.parametrize("path", PROTECTED_ENDPOINTS)
def test_protected_routes_reject_wrong_key_with_401(client: TestClient, path: str):
    resp = client.get(path, headers={"X-API-Key": "definitely-wrong-key"})
    assert resp.status_code == 401


@pytest.mark.parametrize("path", PROTECTED_ENDPOINTS)
def test_protected_routes_reject_non_ascii_key_with_401(client: TestClient, path: str):
    req = client.build_request(
        "GET", path, headers={"X-API-Key": b"bad-key-\xe2\x98\x83-\xc3\xa9"}
    )
    resp = client.send(req)
    assert resp.status_code == 401


def test_health_is_public_without_key(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "up"


def test_records_paging_and_validation(
    client: TestClient, test_db_engine, valid_api_key: str
):
    headers = {"X-API-Key": valid_api_key}

    with test_db_engine.connect() as conn:
        db_total = conn.execute(text("SELECT count(*) FROM records")).scalar_one()

    resp = client.get("/records?limit=5&offset=0", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == db_total
    assert len(data["items"]) == min(5, db_total)

    too_large = client.get("/records?limit=1001", headers=headers)
    assert too_large.status_code == 422


def test_get_two_records_match_sql_and_missing_returns_404(
    client: TestClient, test_db_engine, valid_api_key: str
):
    headers = {"X-API-Key": valid_api_key}

    with test_db_engine.connect() as conn:
        sample_rows = (
            conn.execute(
                text(
                    """
                    SELECT id, source, source_row, practice_code, practice_name, postcode,
                           status, patient_count, quantity, actual_cost, snomed_code
                    FROM records
                    ORDER BY id ASC
                    LIMIT 2
                    """
                )
            )
            .mappings()
            .all()
        )

    assert len(sample_rows) >= 2, "Test DB must have at least 2 records"

    for sql_row in sample_rows[:2]:
        rec_id = sql_row["id"]
        resp = client.get(f"/records/{rec_id}", headers=headers)
        assert resp.status_code == 200
        api_row = resp.json()
        assert api_row["id"] == sql_row["id"]
        assert api_row["source"] == sql_row["source"]
        assert api_row["source_row"] == sql_row["source_row"]
        assert api_row["practice_code"] == sql_row["practice_code"]
        assert api_row["practice_name"] == sql_row["practice_name"]
        assert api_row["postcode"] == sql_row["postcode"]
        assert api_row["status"] == sql_row["status"]
        assert api_row["snomed_code"] == sql_row["snomed_code"]
        for num_col in ("patient_count", "quantity", "actual_cost"):
            expected_val = (
                None if sql_row[num_col] is None else str(Decimal(str(sql_row[num_col])))
            )
            assert api_row[num_col] == expected_val

    missing = client.get("/records/999999999", headers=headers)
    assert missing.status_code == 404


def test_quality_report_matches_sql_and_gate_semantics(
    client: TestClient, test_db_engine, valid_api_key: str
):
    headers = {"X-API-Key": valid_api_key}

    with test_db_engine.connect() as conn:
        db_sources = (
            conn.execute(
                text(
                    """
                    SELECT source, rows_loaded, rows_rejected, rejection_rate_pct,
                           missing_cost_rows, most_common_rejection_reason
                    FROM v_quality_by_source
                    ORDER BY source ASC
                    """ 
                )
            )
            .mappings()
            .all()
        )

    resp = client.get("/quality-report", headers=headers)
    assert resp.status_code == 200
    report = resp.json()

    expected_warnings = sum(
        1
        for r in report["rules"]
        if (r.get("severity") or "").upper() in {"WARNING", "WARN"}
    )
    failed_warnings = sum(
        1
        for r in report["rules"]
        if (r.get("severity") or "").upper() in {"WARNING", "WARN"}
        and (r.get("status") or "").upper() == "FAIL"
    )

    assert report["overall_status"] == "PASS"
    assert report["overall_status"] == "PASS"
    assert report["warning_count"] == 3
    assert len(report["rules"]) == 11

    assert len(report["by_source"]) == len(db_sources)
    for api_src, db_src in zip(report["by_source"], db_sources):
        assert api_src["source"] == db_src["source"]
        assert api_src["rows_loaded"] == db_src["rows_loaded"]
        assert api_src["rows_rejected"] == db_src["rows_rejected"]
        assert api_src["missing_cost_rows"] == db_src["missing_cost_rows"]
        assert (
            api_src["most_common_rejection_reason"]
            == db_src["most_common_rejection_reason"]
        )
        assert api_src["rejection_rate_pct"] == str(
            Decimal(str(db_src["rejection_rate_pct"]))
        )
        

def test_g2_drill_must_fail():
    assert 1 == 2
