"""Tests for category filtering via GET /expenses?category=..."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _create(client: TestClient, **overrides) -> dict:
    payload = {
        "title": "Item",
        "amount": 100,
        "category": "Food",
        "date": "2026-08-01",
    }
    payload.update(overrides)
    return client.post("/expenses", json=payload).json()


class TestFilterByCategory:
    def test_filter_returns_only_matching_category(self, client: TestClient) -> None:
        _create(client, title="Lunch", category="Food")
        _create(client, title="Bus ticket", category="Travel")

        response = client.get("/expenses", params={"category": "Food"})
        results = response.json()

        assert response.status_code == 200
        assert len(results) == 1
        assert results[0]["title"] == "Lunch"

    def test_filter_is_case_insensitive(self, client: TestClient) -> None:
        _create(client, title="Lunch", category="Food")

        response = client.get("/expenses", params={"category": "fOOd"})
        results = response.json()

        assert len(results) == 1
        assert results[0]["title"] == "Lunch"

    def test_filter_with_no_matches_returns_empty_list(self, client: TestClient) -> None:
        _create(client, title="Lunch", category="Food")

        response = client.get("/expenses", params={"category": "Entertainment"})
        assert response.status_code == 200
        assert response.json() == []

    def test_no_filter_returns_all_categories(self, client: TestClient) -> None:
        _create(client, title="Lunch", category="Food")
        _create(client, title="Movie", category="Entertainment")

        response = client.get("/expenses")
        assert len(response.json()) == 2
