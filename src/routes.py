"""
API routes.

Route handlers are intentionally thin: they parse/validate input (mostly
delegated to Pydantic schemas), invoke the service layer, and shape the
HTTP response. No business logic lives here.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query, status

from src.schemas import (
    DeleteResponse,
    ErrorResponse,
    ExpenseCreate,
    ExpenseResponse,
    TotalResponse,
)
from src.services import ExpenseService
from src.storage import JsonExpenseStorage, get_storage
from src.utils import expense_to_response

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/expenses", tags=["Expenses"])


def get_expense_service(storage: JsonExpenseStorage = Depends(get_storage)) -> ExpenseService:
    """FastAPI dependency that builds an ``ExpenseService`` per request."""

    return ExpenseService(storage=storage)


@router.post(
    "",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new expense",
    description=(
        "Creates a new expense record with the supplied title, amount, "
        "category, and date. The category is normalized (e.g. 'food' "
        "becomes 'Food') and the record is assigned a unique, "
        "monotonically increasing ID."
    ),
    responses={
        201: {"description": "Expense created successfully.", "model": ExpenseResponse},
        422: {"description": "Validation error in the request payload.", "model": ErrorResponse},
    },
)
def create_expense(
    payload: ExpenseCreate,
    service: ExpenseService = Depends(get_expense_service),
) -> ExpenseResponse:
    expense = service.create_expense(payload)
    return expense_to_response(expense)


@router.get(
    "",
    response_model=list[ExpenseResponse],
    status_code=status.HTTP_200_OK,
    summary="List all expenses",
    description=(
        "Returns all expenses, optionally filtered by category via the "
        "`category` query parameter. Filtering is case-insensitive."
    ),
    responses={
        200: {"description": "List of expenses returned successfully."},
    },
)
def list_expenses(
    category: str | None = Query(
        default=None,
        description="Optional category to filter results by (case-insensitive).",
        examples=["Food"],
    ),
    service: ExpenseService = Depends(get_expense_service),
) -> list[ExpenseResponse]:
    expenses = service.list_expenses(category=category)
    return [expense_to_response(expense) for expense in expenses]


@router.get(
    "/total",
    response_model=TotalResponse,
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK,
    summary="Get the total of all expenses, or a category subtotal",
    description=(
        "Returns the sum of all expense amounts. If the `category` query "
        "parameter is supplied, returns the subtotal for that category "
        "instead, along with the (normalized) category name. The "
        "`category` field is omitted from the response entirely when no "
        "filter was applied."
    ),
    responses={
        200: {"description": "Total computed successfully."},
    },
)
def get_total(
    category: str | None = Query(
        default=None,
        description="Optional category to scope the total to (case-insensitive).",
        examples=["Food"],
    ),
    service: ExpenseService = Depends(get_expense_service),
) -> TotalResponse:
    total = service.get_total(category=category)
    if category is None:
        return TotalResponse(total=total)
    return TotalResponse(category=category.strip().title(), total=total)


@router.delete(
    "/{expense_id}",
    response_model=DeleteResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete an expense by ID",
    description="Deletes the expense with the given ID. Returns 404 if it does not exist.",
    responses={
        200: {"description": "Expense deleted successfully.", "model": DeleteResponse},
        404: {"description": "No expense with the given ID exists.", "model": ErrorResponse},
    },
)
def delete_expense(
    expense_id: int,
    service: ExpenseService = Depends(get_expense_service),
) -> DeleteResponse:
    # ExpenseNotFoundError propagates to the centralized exception handler
    # registered in main.py, which converts it into a 404 JSON response;
    # routes never need to translate domain exceptions themselves.
    service.delete_expense(expense_id)
    return DeleteResponse(message=f"Expense with id {expense_id} was deleted successfully.")
