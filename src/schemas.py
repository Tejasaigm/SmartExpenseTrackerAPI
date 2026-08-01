"""
Public API request/response schemas.

These models define the HTTP contract of the API and perform all input
validation. Keeping validation here (rather than in routes or services)
means FastAPI can automatically generate accurate OpenAPI documentation
and return consistent 422 responses for malformed input.
"""

from __future__ import annotations

import math
from datetime import date as date_type

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.config import get_settings

_settings = get_settings()


class ExpenseCreate(BaseModel):
    """Payload accepted by ``POST /expenses``.

    ``extra="forbid"`` rejects unknown fields outright, which satisfies
    the requirement to reject malformed/unexpected JSON shapes rather
    than silently ignoring extra data supplied by a client.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(
        ...,
        description="Short human-readable label for the expense.",
        examples=["Groceries"],
    )
    amount: float = Field(
        ...,
        description="Monetary amount spent. Must be a positive, finite number.",
        examples=[1200.0],
    )
    category: str = Field(
        ...,
        description="Category the expense belongs to (e.g. Food, Travel).",
        examples=["Food"],
    )
    date: date_type = Field(
        ...,
        description="Date the expense occurred, in ISO 8601 (YYYY-MM-DD) format.",
        examples=["2026-08-01"],
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Title cannot be blank or whitespace only.")
        if not (_settings.title_min_length <= len(stripped) <= _settings.title_max_length):
            raise ValueError(
                f"Title must be between {_settings.title_min_length} and "
                f"{_settings.title_max_length} characters long."
            )
        return stripped

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: float) -> float:
        if math.isnan(value) or math.isinf(value):
            raise ValueError("Amount must be a finite number.")
        if value <= 0:
            raise ValueError("Amount must be greater than zero.")
        return round(value, 2)

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Category cannot be blank or whitespace only.")
        # Normalize capitalization: "food", "FOOD", "fOoD" -> "Food".
        return stripped.title()

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: date_type) -> date_type:
        # ``date_type`` parsing already rejects impossible calendar dates
        # (e.g. 2026-02-30) at the Pydantic layer before this validator runs.
        min_allowed = date_type(1900, 1, 1)
        if value < min_allowed:
            raise ValueError("Date is unrealistically far in the past.")
        return value


class ExpenseResponse(BaseModel):
    """Representation of an expense returned to API clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="Unique identifier of the expense.", examples=[1])
    title: str = Field(..., description="Short human-readable label.", examples=["Groceries"])
    amount: float = Field(..., description="Monetary amount spent.", examples=[1200.0])
    category: str = Field(..., description="Normalized category name.", examples=["Food"])
    date: date_type = Field(..., description="ISO 8601 date of the expense.", examples=["2026-08-01"])


class TotalResponse(BaseModel):
    """Response for ``GET /expenses/total``.

    ``category`` is present only when the request was scoped to a
    specific category; it is omitted from the JSON body otherwise (via
    ``response_model_exclude_none`` on the route). This avoids the
    ambiguity of a Union response model while keeping a single,
    predictable schema.
    """

    category: str | None = Field(
        default=None,
        description="The category the total applies to. Omitted for the overall total.",
        examples=["Food"],
    )
    total: float = Field(..., description="Sum of matching expense amounts.", examples=[2250.0])


class DeleteResponse(BaseModel):
    """Response returned after successfully deleting an expense."""

    message: str = Field(..., examples=["Expense with id 3 was deleted successfully."])


class ErrorResponse(BaseModel):
    """Standard error envelope returned for all error conditions."""

    detail: str = Field(..., examples=["Expense not found."])
