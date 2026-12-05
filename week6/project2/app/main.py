from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import (
    HealthOut,
    QualityReportOut,
    QualityRuleItem,
    RecordListOut,
    RecordOut,
    SourceQualityItem,
)

app = FastAPI(title="Week 6 Project 2 API", version="0.2.0")

# Rule IDs that represent non-blocking warning/check rows in the Week 5 run where
# the gate passed despite non-zero counts or FAIL labels in quality_results.
NON_BLOCKING_WARNING_RULES = {"QR-05", "QR-06", "QR-08"}


@app.get("/health", response_model=HealthOut)
def health(response: Response, db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1")).scalar_one()
        return HealthOut(status="ok", database="up")
    except SQLAlchemyError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthOut(status="degraded", database="down")


@app.get("/records", response_model=RecordListOut)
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


@app.get("/records/{record_id}", response_model=RecordOut)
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


@app.get(
    "/quality-report",
    response_model=QualityReportOut,
    summary="Quality report across latest rule checks",
    description=(
        "Returns the latest row per rule_id using DISTINCT ON (rule_id) so rules from "
        "earlier/separate runs (such as RULE_EPD_NON_NULL_ACTUAL_COST) remain visible, "
        "alongside per-source metrics from v_quality_by_source. Decimal fields (such as "
        "rejection_rate_pct) are serialized as JSON strings by Pydantic v2."
    ),
)
def quality_report(db: Session = Depends(get_db)):
    rule_rows = db.execute(
        text(
            """
            SELECT run_id, rule_id, status, failed_count, total_count, checked_at
            FROM (
                SELECT DISTINCT ON (rule_id)
                    run_id,
                    rule_id,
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

    blocking_fail = any(
        (r.status or "").upper() == "FAIL" and r.rule_id not in NON_BLOCKING_WARNING_RULES
        for r in rules
    )
    has_warn = any(
        (r.status or "").upper() == "WARN"
        or ((r.status or "").upper() == "FAIL" and r.rule_id in NON_BLOCKING_WARNING_RULES)
        for r in rules
    )

    if blocking_fail:
        overall_status = "FAIL"
    elif has_warn:
        overall_status = "PASS"
    else:
        overall_status = "PASS"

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
        rules=rules,
        by_source=[SourceQualityItem.model_validate(dict(s)) for s in source_rows],
    )
