"""
Application entry point.

Wires together configuration, logging, routes, and centralized exception
handling into a single FastAPI application instance. Run with:

    uvicorn src.main:app --reload
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.config import get_settings
from src.exceptions import (
    ExpenseNotFoundError,
    ExpenseTrackerError,
    InvalidExpenseDataError,
    StorageCorruptedError,
)
from src.logging_config import configure_logging
from src.routes import router as expenses_router

configure_logging()
logger = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=settings.app_description,
    contact={
        "name": settings.contact_name,
        "url": settings.contact_url,
        "email": settings.contact_email,
    },
    license_info={
        "name": settings.license_name,
        "url": settings.license_url,
    },
)

app.include_router(expenses_router)


@app.on_event("startup")
def on_startup() -> None:
    logger.info("%s v%s starting up.", settings.app_name, settings.app_version)


@app.exception_handler(ExpenseNotFoundError)
async def handle_expense_not_found(request: Request, exc: ExpenseNotFoundError) -> JSONResponse:
    logger.warning("Expense not found: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "Expense not found."},
    )


@app.exception_handler(StorageCorruptedError)
async def handle_storage_corrupted(request: Request, exc: StorageCorruptedError) -> JSONResponse:
    logger.error("Storage corrupted: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Expense storage is currently unavailable due to a data error."},
    )


@app.exception_handler(InvalidExpenseDataError)
async def handle_invalid_expense_data(request: Request, exc: InvalidExpenseDataError) -> JSONResponse:
    logger.error("Invalid stored expense data: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Expense storage contains invalid data."},
    )


@app.exception_handler(ExpenseTrackerError)
async def handle_generic_domain_error(request: Request, exc: ExpenseTrackerError) -> JSONResponse:
    logger.error("Unhandled domain error: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI's default validation error format is verbose and can leak
    # internal field paths in an inconsistent shape. We normalize it to
    # the same {"detail": "..."} envelope used by every other error path,
    # while still surfacing the first (most relevant) message to the client.
    errors = exc.errors()
    if errors:
        first_error = errors[0]
        field = ".".join(str(part) for part in first_error["loc"] if part != "body")
        message = first_error["msg"]
        detail = f"Validation error on field '{field}': {message}" if field else message
    else:
        detail = "Invalid request payload."
    logger.warning("Validation error: %s", detail)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": detail},
    )


@app.exception_handler(Exception)
async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
    # Last line of defense: never let a raw traceback reach the client.
    logger.critical("Unhandled exception while processing %s %s: %s", request.method, request.url, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )
