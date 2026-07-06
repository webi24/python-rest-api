"""
Inventory Management System - Flask REST API
==============================================
Provides CRUD endpoints for an in-memory inventory "database" (a simple
Python list of dicts, simulating storage), plus routes that integrate
with the OpenFoodFacts external API to enrich/import product data.
"""
from flask import Flask, jsonify, request
import requests

app = Flask(__name__)

# ---------------------------------------------------------------------------
# In-memory "database" - a list of dicts simulating persistent storage.
# Each item always contains a unique integer "id".
# ---------------------------------------------------------------------------
inventory = []
next_id = 1


def _find_item(item_id):
    """Return the inventory item with the given id, or None."""
    return next((item for item in inventory if item["id"] == item_id), None)


def _generate_id():
    """Return the next available id and increment the internal counter."""
    global next_id
    current = next_id
    next_id += 1
    return current


# ---------------------------------------------------------------------------
# OpenFoodFacts external API helpers
# ---------------------------------------------------------------------------
OFF_BARCODE_URL = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
OFF_SEARCH_URL = "https://world.openfoodfacts.org/cgi/search.pl"


def fetch_product_by_barcode(barcode):
    """Query OpenFoodFacts for a single product by barcode.

    Returns a normalized dict, or None if no product was found.
    Raises requests.RequestException on network/HTTP failure.
    """
    response = requests.get(OFF_BARCODE_URL.format(barcode=barcode), timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("status") != 1:
        return None

    product = data.get("product", {})
    return {
        "barcode": barcode,
        "name": product.get("product_name") or "Unknown",
        "brand": product.get("brands") or "Unknown",
        "ingredients": product.get("ingredients_text") or "",
        "category": product.get("categories") or "",
        "image_url": product.get("image_url") or "",
    }


def fetch_products_by_name(name, page_size=5):
    """Query the OpenFoodFacts search endpoint by product name.

    Returns a list of normalized product dicts (possibly empty).
    Raises requests.RequestException on network/HTTP failure.
    """
    params = {
        "search_terms": name,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": page_size,
    }
    response = requests.get(OFF_SEARCH_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    results = []
    for product in data.get("products", []):
        results.append({
            "barcode": product.get("code") or "",
            "name": product.get("product_name") or "Unknown",
            "brand": product.get("brands") or "Unknown",
            "ingredients": product.get("ingredients_text") or "",
            "category": product.get("categories") or "",
            "image_url": product.get("image_url") or "",
        })
    return results


# ---------------------------------------------------------------------------
# CRUD routes: /inventory
# ---------------------------------------------------------------------------
@app.route("/inventory", methods=["GET"])
def get_inventory():
    """GET /inventory -> fetch all items."""
    return jsonify(inventory), 200


@app.route("/inventory/<int:item_id>", methods=["GET"])
def get_item(item_id):
    """GET /inventory/<id> -> fetch a single item."""
    item = _find_item(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404
    return jsonify(item), 200


@app.route("/inventory", methods=["POST"])
def create_item():
    """POST /inventory -> add a new item.

    Required JSON field: name
    Optional JSON fields: brand, barcode, ingredients, category, price, quantity
    """
    data = request.get_json(silent=True)
    if not data or not data.get("name"):
        return jsonify({"error": "Field 'name' is required"}), 400

    item = {
        "id": _generate_id(),
        "name": data.get("name"),
        "brand": data.get("brand", "Unknown"),
        "barcode": data.get("barcode", ""),
        "ingredients": data.get("ingredients", ""),
        "category": data.get("category", ""),
        "price": data.get("price", 0.0),
        "quantity": data.get("quantity", 0),
    }
    inventory.append(item)
    return jsonify(item), 201


@app.route("/inventory/<int:item_id>", methods=["PATCH"])
def update_item(item_id):
    """PATCH /inventory/<id> -> update an item (e.g. price, quantity)."""
    item = _find_item(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No update data provided"}), 400

    allowed_fields = {
        "name", "brand", "barcode", "ingredients", "category", "price", "quantity"
    }
    for key, value in data.items():
        if key in allowed_fields:
            item[key] = value

    return jsonify(item), 200


@app.route("/inventory/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    """DELETE /inventory/<id> -> remove an item."""
    item = _find_item(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404
    inventory.remove(item)
    return jsonify({"message": f"Item {item_id} deleted"}), 200


# ---------------------------------------------------------------------------
# Helper route: search within the local inventory
# ---------------------------------------------------------------------------
@app.route("/inventory/search", methods=["GET"])
def search_inventory():
    """GET /inventory/search?name=<query> -> search local inventory by name."""
    query = request.args.get("name", "").strip().lower()
    if not query:
        return jsonify({"error": "Query parameter 'name' is required"}), 400
    results = [item for item in inventory if query in item["name"].lower()]
    return jsonify(results), 200


# ---------------------------------------------------------------------------
# External API routes (OpenFoodFacts)
# ---------------------------------------------------------------------------
@app.route("/external/barcode/<barcode>", methods=["GET"])
def external_lookup_barcode(barcode):
    """GET /external/barcode/<barcode> -> look up a product on OpenFoodFacts
    without adding it to the inventory."""
    try:
        product = fetch_product_by_barcode(barcode)
    except requests.RequestException as exc:
        return jsonify({"error": f"External API error: {exc}"}), 502

    if not product:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(product), 200


@app.route("/external/search", methods=["GET"])
def external_search_name():
    """GET /external/search?name=<query> -> search OpenFoodFacts by name."""
    name = request.args.get("name")
    if not name:
        return jsonify({"error": "Query parameter 'name' is required"}), 400

    try:
        products = fetch_products_by_name(name)
    except requests.RequestException as exc:
        return jsonify({"error": f"External API error: {exc}"}), 502
    return jsonify(products), 200


@app.route("/external/import", methods=["POST"])
def external_import():
    """POST /external/import -> fetch a product from OpenFoodFacts and add
    it directly to the in-memory inventory array.

    Body (JSON): {"barcode": "..."} OR {"name": "..."}
    Optional: {"price": 0.0, "quantity": 0}
    """
    data = request.get_json(silent=True) or {}
    barcode = data.get("barcode")
    name = data.get("name")
    price = data.get("price", 0.0)
    quantity = data.get("quantity", 0)

    try:
        if barcode:
            product = fetch_product_by_barcode(barcode)
            if not product:
                return jsonify({"error": "Product not found"}), 404
        elif name:
            results = fetch_products_by_name(name, page_size=1)
            if not results:
                return jsonify({"error": "Product not found"}), 404
            product = results[0]
        else:
            return jsonify({"error": "Provide 'barcode' or 'name'"}), 400
    except requests.RequestException as exc:
        return jsonify({"error": f"External API error: {exc}"}), 502

    item = {
        "id": _generate_id(),
        "name": product["name"],
        "brand": product["brand"],
        "barcode": product["barcode"],
        "ingredients": product["ingredients"],
        "category": product["category"],
        "price": price,
        "quantity": quantity,
    }
    inventory.append(item)
    return jsonify(item), 201


if __name__ == "__main__":
    app.run(debug=True)
