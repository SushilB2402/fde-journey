from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["up", "down"]


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    source_row: int
    practice_code: str | None = None
    practice_name: str | None = None
    postcode: str | None = None
    status: str | None = None
    patient_count: Decimal | None = Field(
        default=None, description="Numeric count serialized as JSON string by Pydantic v2"
    )
    quantity: Decimal | None = Field(
        default=None, description="Numeric quantity serialized as JSON string by Pydantic v2"
    )
    actual_cost: Decimal | None = Field(
        default=None, description="Prescribing cost serialized as JSON string by Pydantic v2"
    )
    snomed_code: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RecordListOut(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[RecordOut]


class QualityRuleItem(BaseModel):
    run_id: str
    rule_id: str
    status: str
    failed_count: int | None = None
    total_count: int | None = None
    checked_at: datetime | None = None


class SourceQualityItem(BaseModel):
    source: str
    rows_loaded: int
    rows_rejected: int
    rejection_rate_pct: Decimal = Field(
        description="Percentage serialized as JSON string by Pydantic v2"
    )
    missing_cost_rows: int
    most_common_rejection_reason: str | None = None


class QualityReportOut(BaseModel):
    run_id: str | None = None
    checked_at: datetime | None = None
    overall_status: Literal["PASS", "WARN", "FAIL"]
    rules: list[QualityRuleItem]
    by_source: list[SourceQualityItem]