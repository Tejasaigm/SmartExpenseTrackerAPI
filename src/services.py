"""
Business logic layer.

``ExpenseService`` mediates between the route handlers and the storage
layer. It owns all business rules (ID assignment, filtering, totals,
deletion semantics) so that routes remain thin and storage remains a
dumb persistence mechanism. This separation follows the Single
Responsibility Principle and makes each layer independently testable.
"""

from __future__ import annotations

import logging

from src.exceptions import ExpenseNotFoundError
from src.models import Expense
from src.schemas import ExpenseCreate
from src.storage import JsonExpenseStorage

logger = logging.getLogger(__name__)


class ExpenseService:
    """Encapsulates all expense-related business operations."""

    def __init__(self, storage: JsonExpenseStorage) -> None:
        self._storage = storage

    def create_expense(self, payload: ExpenseCreate) -> Expense:
        """Create and persist a new expense, returning the stored record."""

        expenses = self._storage.load_expenses()
        new_id = self._storage.generate_next_id(expenses)

        expense = Expense(
            id=new_id,
            title=payload.title,
            amount=payload.amount,
            category=payload.category,
            date=payload.date,
        )

        expenses.append(expense)
        self._storage.save_expenses(expenses)

        logger.info("Created expense id=%d title=%r amount=%.2f category=%r",
                    expense.id, expense.title, expense.amount, expense.category)
        return expense

    def list_expenses(self, category: str | None = None) -> list[Expense]:
        """Return all expenses, optionally filtered by category.

        Category filtering is case-insensitive, matching the normalized
        (title-cased) form the category is stored in.
        """

        expenses = self._storage.load_expenses()
        if category is None:
            return expenses

        normalized_filter = category.strip().casefold()
        filtered = [
            expense for expense in expenses
            if expense.category.casefold() == normalized_filter
        ]
        logger.info("Listed %d expense(s) for category filter %r", len(filtered), category)
        return filtered

    def get_total(self, category: str | None = None) -> float:
        """Return the sum of expense amounts, optionally scoped to a category."""

        expenses = self.list_expenses(category=category)
        total = round(sum(expense.amount for expense in expenses), 2)
        return total

    def delete_expense(self, expense_id: int) -> None:
        """Delete the expense with the given ID.

        Raises ``ExpenseNotFoundError`` if no such expense exists. This
        keeps the "not found" decision in the business layer rather than
        scattering ID-existence checks across routes.
        """

        expenses = self._storage.load_expenses()
        remaining = [expense for expense in expenses if expense.id != expense_id]

        if len(remaining) == len(expenses):
            logger.warning("Attempted to delete non-existent expense id=%d", expense_id)
            raise ExpenseNotFoundError(expense_id)

        self._storage.save_expenses(remaining)
        logger.info("Deleted expense id=%d", expense_id)
