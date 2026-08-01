"""
Small, reusable helper functions shared across layers.

Kept deliberately minimal: anything specific to one layer belongs in
that layer's module rather than here, to avoid this file becoming a
dumping ground ("utils" anti-pattern).
"""

from __future__ import annotations

from src.models import Expense
from src.schemas import ExpenseResponse


def expense_to_response(expense: Expense) -> ExpenseResponse:
    """Convert an internal domain ``Expense`` into a public ``ExpenseResponse``."""

    return ExpenseResponse(
        id=expense.id,
        title=expense.title,
        amount=expense.amount,
        category=expense.category,
        date=expense.date,
    )
