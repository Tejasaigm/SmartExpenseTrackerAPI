"""
Shared pytest fixtures.

Every test gets its own temporary JSON file so tests are fully isolated
and deterministic, never touching the real ``expenses.json`` used by a
running application instance, and never leaking state between tests.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from src.main import app
from src.routes import get_storage as routes_get_storage
from src.storage import JsonExpenseStorage


@pytest.fixture()
def storage_path(tmp_path: Path) -> Path:
    """A unique, isolated JSON file path for a single test."""

    return tmp_path / "expenses_test.json"


@pytest.fixture()
def storage(storage_path: Path) -> JsonExpenseStorage:
    """A storage instance bound to the isolated test file."""

    return JsonExpenseStorage(file_path=storage_path)


@pytest.fixture()
def client(storage: JsonExpenseStorage) -> Iterator[TestClient]:
    """A ``TestClient`` with the storage dependency overridden.

    Overriding the dependency (rather than monkeypatching the settings
    object) ensures each test is completely isolated, even when tests
    run in parallel.
    """

    app.dependency_overrides[routes_get_storage] = lambda: storage
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
