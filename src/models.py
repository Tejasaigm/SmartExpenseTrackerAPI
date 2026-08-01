"""
Internal domain model.

``Expense`` represents the persisted, storage-layer shape of an expense
record. It is intentionally kept separate from the request/response
schemas in ``schemas.py``: the domain model is the source of truth for
what is stored on disk, while schemas describe the public API contract.
Keeping them distinct allows either to evolve independently (e.g. adding
an internal-only audit field) without breaking the public API.
"""

from __future__ import annotations

from datetime import date as date_type

from pydantic import BaseModel, ConfigDict


class Expense(BaseModel):
    """Domain representation of a single expense record."""

    model_config = ConfigDict(frozen=False)

    id: int
    title: str
    amount: float
    category: str
    date: date_type
