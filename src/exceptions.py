"""
Domain-level exception hierarchy.

Using dedicated exception types (instead of raising generic ``Exception``
or FastAPI's ``HTTPException`` from within the service layer) keeps the
business logic decoupled from the web framework. Route handlers translate
these domain exceptions into appropriate HTTP responses.
"""

from __future__ import annotations


class ExpenseTrackerError(Exception):
    """Base class for all application-specific errors."""


class ExpenseNotFoundError(ExpenseTrackerError):
    """Raised when an expense with the requested ID does not exist."""

    def __init__(self, expense_id: int) -> None:
        self.expense_id = expense_id
        super().__init__(f"Expense with id {expense_id} was not found.")


class StorageCorruptedError(ExpenseTrackerError):
    """Raised when the underlying JSON storage file cannot be parsed."""

    def __init__(self, message: str = "Expense storage file is corrupted.") -> None:
        super().__init__(message)


class InvalidExpenseDataError(ExpenseTrackerError):
    """Raised when persisted data fails schema validation on load."""

    def __init__(self, message: str = "Stored expense data is invalid.") -> None:
        super().__init__(message)
