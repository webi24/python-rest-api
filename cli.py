"""
Inventory Management CLI
========================
A simple command-line interface that talks to the Flask API over HTTP.

Usage:
    1. Start the API:   python app.py
    2. In another shell: python cli.py
"""
import requests

BASE_URL = "http://127.0.0.1:5000"


def view_inventory():
    """Display every item currently in the inventory."""
    resp = requests.get(f"{BASE_URL}/inventory")
    items = resp.json()
    if not items:
        print("Inventory is empty.")
        return
    for item in items:
        print(
            f"[{item['id']}] {item['name']} | Brand: {item.get('brand')} | "
            f"Price: {item.get('price')} | Qty: {item.get('quantity')}"
        )


def view_item():
    """Display a single item by id."""
    item_id = input("Enter item ID: ").strip()
    resp = requests.get(f"{BASE_URL}/inventory/{item_id}")
    if resp.status_code == 200:
        print(resp.json())
    else:
        print("Error:", resp.json().get("error"))


def add_item():
    """Add a new item directly (manual entry, not from the external API)."""
    name = input("Name: ").strip()
    brand = input("Brand: ").strip()
    price = input("Price: ").strip()
    quantity = input("Quantity: ").strip()

    payload = {"name": name, "brand": brand}
    try:
        payload["price"] = float(price) if price else 0.0
        payload["quantity"] = int(quantity) if quantity else 0
    except ValueError:
        print("Invalid price or quantity.")
        return

    resp = requests.post(f"{BASE_URL}/inventory", json=payload)
    if resp.status_code == 201:
        print("Item added:", resp.json())
    else:
        print("Error:", resp.json().get("error"))


def update_item():
    """Update an existing item's price and/or quantity."""
    item_id = input("Enter item ID to update: ").strip()
    print("Leave a field blank to keep its current value.")
    price = input("New price: ").strip()
    quantity = input("New quantity: ").strip()

    payload = {}
    try:
        if price:
            payload["price"] = float(price)
        if quantity:
            payload["quantity"] = int(quantity)
    except ValueError:
        print("Invalid price or quantity.")
        return

    if not payload:
        print("Nothing to update.")
        return

    resp = requests.patch(f"{BASE_URL}/inventory/{item_id}", json=payload)
    if resp.status_code == 200:
        print("Item updated:", resp.json())
    else:
        print("Error:", resp.json().get("error"))


def delete_item():
    """Delete an item by id."""
    item_id = input("Enter item ID to delete: ").strip()
    resp = requests.delete(f"{BASE_URL}/inventory/{item_id}")
    if resp.status_code == 200:
        print(resp.json().get("message"))
    else:
        print("Error:", resp.json().get("error"))


def find_on_external_api():
    """Search OpenFoodFacts by barcode or name, and optionally import
    the result straight into the inventory."""
    print("Search by (1) barcode or (2) name?")
    choice = input("> ").strip()

    if choice == "1":
        barcode = input("Enter barcode: ").strip()
        resp = requests.get(f"{BASE_URL}/external/barcode/{barcode}")
    else:
        name = input("Enter product name: ").strip()
        resp = requests.get(f"{BASE_URL}/external/search", params={"name": name})

    if resp.status_code != 200:
        print("Error:", resp.json().get("error"))
        return

    print(resp.json())

    add_choice = input("Import this into inventory? (y/n): ").strip().lower()
    if add_choice != "y":
        return

    body = {"barcode": barcode} if choice == "1" else {"name": name}
    price = input("Set price (optional): ").strip()
    quantity = input("Set quantity (optional): ").strip()
    try:
        if price:
            body["price"] = float(price)
        if quantity:
            body["quantity"] = int(quantity)
    except ValueError:
        print("Invalid price/quantity, skipping those fields.")

    import_resp = requests.post(f"{BASE_URL}/external/import", json=body)
    if import_resp.status_code == 201:
        print("Imported:", import_resp.json())
    else:
        print("Error:", import_resp.json().get("error"))


MENU = """
=== Inventory Management CLI ===
1. View all inventory
2. View single item
3. Add new item (manual)
4. Update item (price/stock)
5. Delete item
6. Find product on external API (OpenFoodFacts) + optionally import
7. Exit
"""


def main():
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        if choice == "1":
            view_inventory()
        elif choice == "2":
            view_item()
        elif choice == "3":
            add_item()
        elif choice == "4":
            update_item()
        elif choice == "5":
            delete_item()
        elif choice == "6":
            find_on_external_api()
        elif choice == "7":
            print("Goodbye!")
            break
        else:
            print("Invalid option, try again.")


if __name__ == "__main__":
    main()
