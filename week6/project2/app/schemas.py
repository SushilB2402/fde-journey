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
        default=None,
        description="Numeric count serialized as a JSON string by Pydantic v2 to preserve exact precision.",
    )
    quantity: Decimal | None = Field(
        default=None,
        description="Numeric quantity serialized as a JSON string by Pydantic v2 to preserve exact precision.",
    )
    actual_cost: Decimal | None = Field(
        default=None,
        description="Prescribing cost serialized as a JSON string by Pydantic v2 to preserve exact precision.",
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
    severity: str = Field(
        default="ERROR",
        description="ERROR rules can fail the gate; WARNING rules are reported but do not.",
    )
    status: str = Field(
        description="Stored rule status in quality_results (e.g., PASS, WARN, FAIL)."
    )
    failed_count: int | None = None
    total_count: int | None = None
    checked_at: datetime | None = None


class SourceQualityItem(BaseModel):
    source: str
    rows_loaded: int
    rows_rejected: int
    rejection_rate_pct: Decimal = Field(
        description="Percentage serialized as a JSON string by Pydantic v2 to preserve exact decimal formatting."
    )
    missing_cost_rows: int = Field(
        description="Count of rows with NULL actual_cost; non-EPD sources (epraccur, registrations) have no cost column structurally."
    )
    most_common_rejection_reason: str | None = None


class QualityReportOut(BaseModel):
    run_id: str | None = Field(
        default=None,
        description="Most recent checked_at timestamp's run_id among the latest per-rule rows.",
    )
    checked_at: datetime | None = Field(
        default=None,
        description="Latest checked_at timestamp across the returned per-rule rows.",
    )
    overall_status: Literal["PASS", "WARN", "FAIL"] = Field(
        description=(
            "FAIL when any ERROR-severity rule has status FAIL or WARN, otherwise PASS. "
            "WARNING-severity rules never fail the gate (as in the Week 5 gate); "
            "see warning_count and each rule's severity and status."
        )
    )
    warning_count: int = Field(
        default=0,
        description="Number of WARNING-severity rules whose latest status is FAIL or WARN.",
    )
    rules: list[QualityRuleItem] = Field(
        description="Latest row per rule_id via DISTINCT ON (rule_id), ordered by rule_id."
    )
    by_source: list[SourceQualityItem]
