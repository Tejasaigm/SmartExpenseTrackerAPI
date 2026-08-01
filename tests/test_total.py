"""Tests for GET /expenses/total, with and without a category filter."""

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


class TestOverallTotal:
    def test_total_with_no_expenses_is_zero(self, client: TestClient) -> None:
        response = client.get("/expenses/total")
        assert response.status_code == 200
        assert response.json() == {"total": 0}

    def test_total_sums_all_expenses(self, client: TestClient) -> None:
        _create(client, amount=1000, category="Food")
        _create(client, amount=1250, category="Travel")

        response = client.get("/expenses/total")
        assert response.json() == {"total": 2250}

    def test_total_response_has_no_category_key(self, client: TestClient) -> None:
        _create(client, amount=500)
        response = client.get("/expenses/total")
        assert "category" not in response.json()


class TestCategoryTotal:
    def test_category_total_sums_only_that_category(self, client: TestClient) -> None:
        _create(client, amount=1000, category="Food")
        _create(client, amount=1250, category="Food")
        _create(client, amount=300, category="Travel")

        response = client.get("/expenses/total", params={"category": "Food"})
        body = response.json()

        assert body["category"] == "Food"
        assert body["total"] == 2250

    def test_category_total_is_case_insensitive(self, client: TestClient) -> None:
        _create(client, amount=900, category="Food")

        response = client.get("/expenses/total", params={"category": "food"})
        assert response.json()["total"] == 900

    def test_category_total_with_no_matches_is_zero(self, client: TestClient) -> None:
        _create(client, amount=900, category="Food")

        response = client.get("/expenses/total", params={"category": "Entertainment"})
        assert response.json()["total"] == 0

    def test_category_total_reflects_normalized_category_name(self, client: TestClient) -> None:
        _create(client, amount=500, category="food")

        response = client.get("/expenses/total", params={"category": "FOOD"})
        assert response.json()["category"] == "Food"
