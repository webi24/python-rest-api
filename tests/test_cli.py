"""
Tests for the CLI tool. All HTTP calls to the Flask API are mocked so
these tests do not require a running server.
Run with: pytest
"""
from unittest.mock import patch, MagicMock

import cli


@patch("cli.requests.get")
def test_view_inventory_empty(mock_get, capsys):
    mock_resp = MagicMock()
    mock_resp.json.return_value = []
    mock_get.return_value = mock_resp

    cli.view_inventory()
    captured = capsys.readouterr()
    assert "empty" in captured.out.lower()


@patch("cli.requests.get")
def test_view_inventory_with_items(mock_get, capsys):
    mock_resp = MagicMock()
    mock_resp.json.return_value = [
        {"id": 1, "name": "Milk", "brand": "Silk", "price": 3.0, "quantity": 5}
    ]
    mock_get.return_value = mock_resp

    cli.view_inventory()
    captured = capsys.readouterr()
    assert "Milk" in captured.out


@patch("cli.requests.get")
@patch("builtins.input", side_effect=["1"])
def test_view_item(mock_input, mock_get, capsys):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"id": 1, "name": "Bread"}
    mock_get.return_value = mock_resp

    cli.view_item()
    captured = capsys.readouterr()
    assert "Bread" in captured.out


@patch("cli.requests.post")
@patch("builtins.input", side_effect=["Bread", "Wonder", "2.5", "10"])
def test_add_item(mock_input, mock_post, capsys):
    mock_resp = MagicMock()
    mock_resp.status_code = 201
    mock_resp.json.return_value = {"id": 1, "name": "Bread"}
    mock_post.return_value = mock_resp

    cli.add_item()
    captured = capsys.readouterr()
    assert "Item added" in captured.out


@patch("builtins.input", side_effect=["abc", "Wonder", "not_a_number", "10"])
def test_add_item_invalid_price(mock_input, capsys):
    cli.add_item()
    captured = capsys.readouterr()
    assert "Invalid price or quantity" in captured.out


@patch("cli.requests.patch")
@patch("builtins.input", side_effect=["1", "5.0", "20"])
def test_update_item(mock_input, mock_patch, capsys):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"id": 1, "price": 5.0, "quantity": 20}
    mock_patch.return_value = mock_resp

    cli.update_item()
    captured = capsys.readouterr()
    assert "Item updated" in captured.out


@patch("cli.requests.delete")
@patch("builtins.input", side_effect=["1"])
def test_delete_item(mock_input, mock_delete, capsys):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"message": "Item 1 deleted"}
    mock_delete.return_value = mock_resp

    cli.delete_item()
    captured = capsys.readouterr()
    assert "deleted" in captured.out.lower()


@patch("cli.requests.post")
@patch("cli.requests.get")
@patch("builtins.input", side_effect=["1", "12345", "y", "4.5", "15"])
def test_find_on_external_api_and_import(mock_input, mock_get, mock_post, capsys):
    mock_get_resp = MagicMock()
    mock_get_resp.status_code = 200
    mock_get_resp.json.return_value = {"name": "Almond Milk", "brand": "Silk"}
    mock_get.return_value = mock_get_resp

    mock_post_resp = MagicMock()
    mock_post_resp.status_code = 201
    mock_post_resp.json.return_value = {"id": 1, "name": "Almond Milk"}
    mock_post.return_value = mock_post_resp

    cli.find_on_external_api()
    captured = capsys.readouterr()
    assert "Imported" in captured.out
