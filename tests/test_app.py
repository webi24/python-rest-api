"""
Tests for the Flask API endpoints (CRUD + external API integration).
Run with: pytest
"""
from unittest.mock import patch, MagicMock
import pytest

import app as app_module


@pytest.fixture
def client():
    """Provide a Flask test client with a clean inventory for each test."""
    app_module.app.config["TESTING"] = True
    app_module.inventory.clear()
    app_module.next_id = 1
    with app_module.app.test_client() as test_client:
        yield test_client
    app_module.inventory.clear()


# ---------------------------------------------------------------------------
# CRUD tests
# ---------------------------------------------------------------------------
def test_get_empty_inventory(client):
    resp = client.get("/inventory")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_create_item(client):
    resp = client.post("/inventory", json={"name": "Almond Milk", "price": 3.5, "quantity": 10})
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["name"] == "Almond Milk"
    assert data["id"] == 1
    assert data["price"] == 3.5


def test_create_item_missing_name(client):
    resp = client.post("/inventory", json={"price": 3.5})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_get_single_item(client):
    client.post("/inventory", json={"name": "Bread"})
    resp = client.get("/inventory/1")
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Bread"


def test_get_single_item_not_found(client):
    resp = client.get("/inventory/999")
    assert resp.status_code == 404


def test_update_item(client):
    client.post("/inventory", json={"name": "Milk", "price": 2.0, "quantity": 5})
    resp = client.patch("/inventory/1", json={"price": 2.5, "quantity": 8})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["price"] == 2.5
    assert data["quantity"] == 8
    assert data["name"] == "Milk"  # untouched field preserved


def test_update_item_not_found(client):
    resp = client.patch("/inventory/999", json={"price": 2.5})
    assert resp.status_code == 404


def test_update_item_no_body(client):
    client.post("/inventory", json={"name": "Milk"})
    resp = client.patch("/inventory/1", json=None, content_type="application/json")
    assert resp.status_code == 400


def test_delete_item(client):
    client.post("/inventory", json={"name": "Eggs"})
    resp = client.delete("/inventory/1")
    assert resp.status_code == 200
    resp2 = client.get("/inventory/1")
    assert resp2.status_code == 404


def test_delete_item_not_found(client):
    resp = client.delete("/inventory/999")
    assert resp.status_code == 404


def test_search_inventory(client):
    client.post("/inventory", json={"name": "Almond Milk"})
    client.post("/inventory", json={"name": "Oat Milk"})
    client.post("/inventory", json={"name": "Bread"})
    resp = client.get("/inventory/search", query_string={"name": "milk"})
    assert resp.status_code == 200
    assert len(resp.get_json()) == 2


def test_search_inventory_missing_query(client):
    resp = client.get("/inventory/search")
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# External API tests (OpenFoodFacts calls are mocked)
# ---------------------------------------------------------------------------
@patch("app.requests.get")
def test_external_lookup_barcode(mock_get, client):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "status": 1,
        "product": {
            "product_name": "Organic Almond Milk",
            "brands": "Silk",
            "ingredients_text": "Filtered water, almonds",
        },
    }
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    resp = client.get("/external/barcode/12345")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["name"] == "Organic Almond Milk"
    assert data["brand"] == "Silk"


@patch("app.requests.get")
def test_external_lookup_barcode_not_found(mock_get, client):
    mock_response = MagicMock()
    mock_response.json.return_value = {"status": 0}
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    resp = client.get("/external/barcode/00000")
    assert resp.status_code == 404


@patch("app.requests.get")
def test_external_lookup_network_error(mock_get, client):
    import requests
    mock_get.side_effect = requests.RequestException("timeout")

    resp = client.get("/external/barcode/12345")
    assert resp.status_code == 502


@patch("app.requests.get")
def test_external_search_name(mock_get, client):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "products": [
            {"code": "111", "product_name": "Oat Milk", "brands": "Oatly"}
        ]
    }
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    resp = client.get("/external/search", query_string={"name": "oat milk"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data[0]["name"] == "Oat Milk"


def test_external_search_missing_name(client):
    resp = client.get("/external/search")
    assert resp.status_code == 400


@patch("app.requests.get")
def test_external_import_by_barcode(mock_get, client):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "status": 1,
        "product": {
            "product_name": "Soy Milk",
            "brands": "Silk",
            "ingredients_text": "Water, soybeans",
        },
    }
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    resp = client.post(
        "/external/import", json={"barcode": "555", "price": 4.0, "quantity": 20}
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["name"] == "Soy Milk"
    assert data["price"] == 4.0
    assert data["quantity"] == 20

    # confirm it actually landed in the inventory array
    inv_resp = client.get("/inventory")
    assert len(inv_resp.get_json()) == 1


@patch("app.requests.get")
def test_external_import_by_name(mock_get, client):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "products": [
            {"code": "222", "product_name": "Coconut Water", "brands": "Vita Coco"}
        ]
    }
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    resp = client.post("/external/import", json={"name": "coconut water"})
    assert resp.status_code == 201
    assert resp.get_json()["name"] == "Coconut Water"


def test_external_import_missing_params(client):
    resp = client.post("/external/import", json={})
    assert resp.status_code == 400
