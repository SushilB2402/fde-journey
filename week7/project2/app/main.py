import logging

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Response, Security, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import api_key_header, require_api_key
from app.db import get_db
from app.observability import configure_telemetry, install_request_logging
from app.schemas import (
    HealthOut,
    QualityReportOut,
    QualityRuleItem,
    RecordListOut,
    RecordOut,
    SourceQualityItem,
)

logger = logging.getLogger(__name__)

API_DESCRIPTION = """
Read and quality-reporting API for the Week 6 healthcare prescribing and reference dataset.

* **`/health`** is public so container and monitoring health checks can probe database reachability without credentials.
* **`/records`**, **`/records/{record_id}`**, and **`/quality-report`** require a valid **`X-API-Key`** header.
  Click **Authorize** above and enter your API key before running protected endpoints in `/docs`.
"""

configure_telemetry()

app = FastAPI(
    title="NHS Prescribing & Reference Data API",
    description=API_DESCRIPTION,
    version="0.3.0",
)

data_router = APIRouter(
    dependencies=[
        Security(api_key_header),
        Depends(require_api_key),
    ]
)


@app.get(
    "/health",
    response_model=HealthOut,
    summary="Check API and database health (public)",
)
def health(response: Response, db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1")).scalar_one()
        return HealthOut(status="ok", database="up")
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", exc)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthOut(status="degraded", database="down")


@data_router.get(
    "/records",
    response_model=RecordListOut,
    summary="List paginated and filtered records",
)
def list_records(
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    source: str | None = Query(default=None),
    practice_code: str | None = Query(default=None),
    record_status: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    filters = []
    if source:
        filters.append(text("source = :source"))
    if practice_code:
        filters.append(text("practice_code = :practice_code"))
    if record_status:
        filters.append(text("status = :record_status"))

    where_clause = ""
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if filters:
        where_clause = "WHERE " + " AND ".join(f.text for f in filters)
        if source:
            params["source"] = source
        if practice_code:
            params["practice_code"] = practice_code
        if record_status:
            params["record_status"] = record_status

    total = db.execute(
        text(f"SELECT count(*) FROM records {where_clause}"),
        params,
    ).scalar_one()

    rows = db.execute(
        text(
            f"""
            SELECT id, source, source_row, practice_code, practice_name, postcode,
                   status, patient_count, quantity, actual_cost, snomed_code,
                   created_at, updated_at
            FROM records
            {where_clause}
            ORDER BY id ASC
            LIMIT :limit OFFSET :offset
            """
        ),
        params,
    ).mappings().all()

    return RecordListOut(
        total=total,
        limit=limit,
        offset=offset,
        items=[RecordOut.model_validate(dict(r)) for r in rows],
    )


@data_router.get(
    "/records/{record_id}",
    response_model=RecordOut,
    summary="Fetch a single record by ID",
)
def get_record(record_id: int, db: Session = Depends(get_db)):
    row = db.execute(
        text(
            """
            SELECT id, source, source_row, practice_code, practice_name, postcode,
                   status, patient_count, quantity, actual_cost, snomed_code,
                   created_at, updated_at
            FROM records
            WHERE id = :record_id
            """
        ),
        {"record_id": record_id},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail=f"Record {record_id} not found")

    return RecordOut.model_validate(dict(row))


@data_router.get(
    "/quality-report",
    response_model=QualityReportOut,
    summary="Get data quality rules and source summary",
    description=(
        "Returns the latest row per rule_id via DISTINCT ON (rule_id) so rules from "
        "earlier or separate runs (such as RULE_EPD_NON_NULL_ACTUAL_COST) remain visible. "
        "overall_status is FAIL when any ERROR-severity rule has status FAIL or WARN; "
        "warning_count counts WARNING-severity rules with status FAIL or WARN. "
        "Decimal fields (such as rejection_rate_pct) are serialized as JSON strings by Pydantic v2."
    ),
)
def quality_report(db: Session = Depends(get_db)):
    rule_rows = db.execute(
        text(
            """
            SELECT run_id, rule_id, severity, status, failed_count, total_count, checked_at
            FROM (
                SELECT DISTINCT ON (rule_id)
                    run_id,
                    rule_id,
                    severity,
                    status,
                    failed_count,
                    total_count,
                    checked_at
                FROM quality_results
                ORDER BY rule_id ASC, checked_at DESC NULLS LAST, id DESC
            ) latest_per_rule
            ORDER BY rule_id ASC
            """
        )
    ).mappings().all()

    rules = [QualityRuleItem.model_validate(dict(r)) for r in rule_rows]

    latest_run_id: str | None = None
    latest_checked_at = None
    if rules:
        latest_rule = max(
            rules,
            key=lambda r: (
                r.checked_at is not None,
                r.checked_at,
                r.run_id,
            ),
        )
        latest_run_id = latest_rule.run_id
        latest_checked_at = latest_rule.checked_at

    has_error_blocking = any(
        (r.severity or "").upper() == "ERROR"
        and (r.status or "").upper() in {"FAIL", "WARN"}
        for r in rules
    )
    overall_status = "FAIL" if has_error_blocking else "PASS"

    warning_count = sum(
        1
        for r in rules
        if (r.severity or "").upper() in {"WARNING", "WARN"}
        and (r.status or "").upper() == "FAIL"
    )

    source_rows = db.execute(
        text(
            """
            SELECT source, rows_loaded, rows_rejected, rejection_rate_pct,
                   missing_cost_rows, most_common_rejection_reason
            FROM v_quality_by_source
            ORDER BY source ASC
            """
        )
    ).mappings().all()

    return QualityReportOut(
        run_id=latest_run_id,
        checked_at=latest_checked_at,
        overall_status=overall_status,
        warning_count=warning_count,
        rules=rules,
        by_source=[SourceQualityItem.model_validate(dict(s)) for s in source_rows],
    )


app.include_router(data_router)

install_request_logging(app)
