from __future__ import annotations

import re
from typing import Literal
from pydantic import BaseModel, Field, field_validator

from datetime import date


class EmailFields(BaseModel):
    sender_name: str | None = Field(default=None, description="Name of the email sender")
    people: list[str] = Field(default_factory=list, description="People mentioned in the email other than the sender")
    date: str | None = Field(default=None, description="ISO date YYYY-MM-DD or null")
    amount: float | None = Field(default=None, description="Numeric amount or null")
    currency: str | None = Field(default=None, description="3-letter ISO currency code or null")
    summary: str = Field(..., min_length=1, description="Concise summary of the email")

    @field_validator("date")
    @classmethod
    def validate_iso_date(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cleaned):
            raise ValueError(f"Expected YYYY-MM-DD date, got: {value!r}")
        try:
            date.fromisoformat(cleaned)
        except ValueError:
            raise ValueError(f"Not a real calendar date: {value!r}")
        return cleaned

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        code = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", code):
            raise ValueError(f"Expected 3-letter currency code, got: {value!r}")
        return code


class ExtractionError(BaseModel):
    status: Literal["error"] = "error"
    error_type: str
    message: str
    raw_output: str