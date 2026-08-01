"""Tests for DELETE /expenses/{id}."""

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


class TestDeleteExpense:
    def test_delete_existing_expense_returns_200(self, client: TestClient) -> None:
        created = _create(client)
        response = client.delete(f"/expenses/{created['id']}")
        assert response.status_code == 200
        assert "message" in response.json()

    def test_deleted_expense_no_longer_appears_in_list(self, client: TestClient) -> None:
        created = _create(client)
        client.delete(f"/expenses/{created['id']}")

        response = client.get("/expenses")
        assert response.json() == []

    def test_delete_nonexistent_expense_returns_404(self, client: TestClient) -> None:
        response = client.delete("/expenses/9999")
        assert response.status_code == 404
        assert response.json() == {"detail": "Expense not found."}

    def test_delete_only_removes_target_expense(self, client: TestClient) -> None:
        first = _create(client, title="Keep me")
        second = _create(client, title="Delete me")

        client.delete(f"/expenses/{second['id']}")

        remaining = client.get("/expenses").json()
        assert len(remaining) == 1
        assert remaining[0]["id"] == first["id"]

    def test_repeated_delete_of_same_id_returns_404_second_time(self, client: TestClient) -> None:
        created = _create(client)
        first_delete = client.delete(f"/expenses/{created['id']}")
        second_delete = client.delete(f"/expenses/{created['id']}")

        assert first_delete.status_code == 200
        assert second_delete.status_code == 404

    def test_delete_with_invalid_id_type_returns_422(self, client: TestClient) -> None:
        response = client.delete("/expenses/not-an-integer")
        assert response.status_code == 422
