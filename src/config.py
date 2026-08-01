"""
Application configuration.

Centralizes all configurable values so that no module needs to hardcode
paths, metadata, or environment-dependent settings.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings.

    Values can be overridden via environment variables (e.g. an ``.env``
    file) without touching the source code, following the 12-factor app
    principle of externalized configuration.
    """

    model_config = SettingsConfigDict(env_prefix="EXPENSE_TRACKER_", extra="ignore")

    app_name: str = "Smart Expense Tracker API"
    app_version: str = "1.0.0"
    app_description: str = (
        "A production-quality REST API for tracking personal expenses, "
        "built with FastAPI and a JSON-file storage backend."
    )
    contact_name: str = "Engineering Team"
    contact_url: str = "https://example.com"
    contact_email: str = "engineering@example.com"
    license_name: str = "MIT"
    license_url: str = "https://opensource.org/licenses/MIT"

    # Storage
    data_file: Path = Path(__file__).resolve().parent.parent / "expenses.json"

    # Validation constraints
    title_min_length: int = 2
    title_max_length: int = 100

    # Logging
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return a cached, process-wide ``Settings`` instance.

    ``lru_cache`` ensures the settings object is constructed once and
    reused, avoiding repeated environment parsing while still allowing
    tests to override behavior via dependency overrides if needed.
    """

    return Settings()
