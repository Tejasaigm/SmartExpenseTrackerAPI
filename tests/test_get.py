"""Tests for GET /expenses (listing, empty storage, persistence, large datasets)."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from src.storage import JsonExpenseStorage


def _create(client: TestClient, **overrides) -> dict:
    payload = {
        "title": "Groceries",
        "amount": 100,
        "category": "Food",
        "date": "2026-08-01",
    }
    payload.update(overrides)
    response = client.post("/expenses", json=payload)
    return response.json()


class TestListExpenses:
    def test_empty_storage_returns_empty_list(self, client: TestClient) -> None:
        response = client.get("/expenses")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_returns_all_created_expenses(self, client: TestClient) -> None:
        _create(client, title="A")
        _create(client, title="B")
        response = client.get("/expenses")
        titles = {item["title"] for item in response.json()}
        assert titles == {"A", "B"}

    def test_list_reflects_persistence_across_requests(
        self, client: TestClient, storage: JsonExpenseStorage
    ) -> None:
        _create(client, title="Persisted")
        raw = json.loads(storage.file_path.read_text(encoding="utf-8"))
        assert len(raw) == 1
        assert raw[0]["title"] == "Persisted"

    def test_handles_large_dataset(self, client: TestClient) -> None:
        for i in range(150):
            _create(client, title=f"Item {i}", amount=i + 1)
        response = client.get("/expenses")
        assert response.status_code == 200
        assert len(response.json()) == 150

    def test_repeated_get_requests_are_stable(self, client: TestClient) -> None:
        _create(client, title="Stable")
        first = client.get("/expenses").json()
        second = client.get("/expenses").json()
        assert first == second

    def test_corrupted_json_returns_500(self, client: TestClient, storage: JsonExpenseStorage) -> None:
        storage.file_path.parent.mkdir(parents=True, exist_ok=True)
        storage.file_path.write_text("{not valid json at all", encoding="utf-8")
        response = client.get("/expenses")
        assert response.status_code == 500
        assert "detail" in response.json()

    def test_empty_file_treated_as_no_expenses(self, client: TestClient, storage: JsonExpenseStorage) -> None:
        storage.file_path.parent.mkdir(parents=True, exist_ok=True)
        storage.file_path.write_text("", encoding="utf-8")
        response = client.get("/expenses")
        assert response.status_code == 200
        assert response.json() == []
