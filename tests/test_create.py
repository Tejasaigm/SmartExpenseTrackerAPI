"""Tests for POST /expenses (creation and validation)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _valid_payload(**overrides) -> dict:
    payload = {
        "title": "Groceries",
        "amount": 1200,
        "category": "Food",
        "date": "2026-08-01",
    }
    payload.update(overrides)
    return payload


class TestCreateExpenseSuccess:
    def test_create_expense_returns_201(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload())
        assert response.status_code == 201

    def test_create_expense_returns_expected_body(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload())
        body = response.json()
        assert body["id"] == 1
        assert body["title"] == "Groceries"
        assert body["amount"] == 1200
        assert body["category"] == "Food"
        assert body["date"] == "2026-08-01"

    def test_category_is_normalized(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(category="food"))
        assert response.json()["category"] == "Food"

    def test_title_whitespace_is_trimmed(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(title="  Groceries  "))
        assert response.json()["title"] == "Groceries"

    def test_ids_increment_across_creates(self, client: TestClient) -> None:
        first = client.post("/expenses", json=_valid_payload(title="First"))
        second = client.post("/expenses", json=_valid_payload(title="Second"))
        assert first.json()["id"] == 1
        assert second.json()["id"] == 2

    def test_ids_are_not_reused_after_deletion(self, client: TestClient) -> None:
        client.post("/expenses", json=_valid_payload(title="First"))
        client.post("/expenses", json=_valid_payload(title="Second"))
        client.delete("/expenses/2")
        third = client.post("/expenses", json=_valid_payload(title="Third"))
        assert third.json()["id"] == 3

    def test_decimal_amount_accepted(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(amount=99.99))
        assert response.status_code == 201
        assert response.json()["amount"] == 99.99


class TestCreateExpenseValidation:
    def test_missing_title_returns_422(self, client: TestClient) -> None:
        payload = _valid_payload()
        del payload["title"]
        response = client.post("/expenses", json=payload)
        assert response.status_code == 422

    def test_blank_title_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(title="   "))
        assert response.status_code == 422

    def test_title_too_short_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(title="A"))
        assert response.status_code == 422

    def test_title_too_long_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(title="A" * 101))
        assert response.status_code == 422

    def test_negative_amount_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(amount=-50))
        assert response.status_code == 422

    def test_zero_amount_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(amount=0))
        assert response.status_code == 422

    def test_nan_amount_returns_422(self, client: TestClient) -> None:
        response = client.post(
            "/expenses",
            content='{"title": "Lunch", "amount": NaN, "category": "Food", "date": "2026-08-01"}',
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422

    def test_blank_category_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(category="   "))
        assert response.status_code == 422

    def test_missing_category_returns_422(self, client: TestClient) -> None:
        payload = _valid_payload()
        del payload["category"]
        response = client.post("/expenses", json=payload)
        assert response.status_code == 422

    def test_invalid_date_format_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(date="08/01/2026"))
        assert response.status_code == 422

    def test_impossible_date_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(date="2026-02-30"))
        assert response.status_code == 422

    def test_wrong_data_type_for_amount_returns_422(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(amount="not-a-number"))
        assert response.status_code == 422

    def test_unknown_field_rejected(self, client: TestClient) -> None:
        payload = _valid_payload()
        payload["unexpected_field"] = "surprise"
        response = client.post("/expenses", json=payload)
        assert response.status_code == 422

    def test_malformed_json_returns_422(self, client: TestClient) -> None:
        response = client.post(
            "/expenses",
            content="{not valid json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422

    def test_error_response_has_consistent_shape(self, client: TestClient) -> None:
        response = client.post("/expenses", json=_valid_payload(amount=-1))
        body = response.json()
        assert "detail" in body
        assert isinstance(body["detail"], str)
