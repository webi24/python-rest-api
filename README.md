# Inventory Management System

A Flask REST API for managing retail inventory, enriched with real-time
product data from the [OpenFoodFacts API](https://world.openfoodfacts.org/).
Includes a CLI client and a pytest test suite.

## Features

- **CRUD REST API** for inventory items (Flask)
- **External API integration** with OpenFoodFacts — look up products by
  barcode or name, and import them straight into inventory
- **CLI tool** for employees to manage inventory from the terminal
- **Unit tests** (pytest + `unittest.mock`) covering API routes, the
  external API integration, and the CLI

## Project Structure

```
inventory-management/
├── app.py              # Flask REST API + OpenFoodFacts integration
├── cli.py              # Command-line client
├── requirements.txt
├── README.md
└── tests/
    ├── test_app.py      # API + external API tests
    └── test_cli.py       # CLI tests
```

## Setup

1. Clone the repo and enter the directory:
   ```bash
   git clone <your-repo-url>
   cd inventory-management
   ```

2. Create a virtual environment (recommended) and install dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Run the API server:
   ```bash
   python app.py
   ```
   The API will be available at `http://127.0.0.1:5000`, running with Flask
   debug mode enabled for easier development/debugging.

4. In a second terminal (with the venv activated), run the CLI:
   ```bash
   python cli.py
   ```

## API Endpoints

### Inventory CRUD

| Method | Endpoint                | Description                     |
|--------|--------------------------|----------------------------------|
| GET    | `/inventory`             | Fetch all items                 |
| GET    | `/inventory/<id>`        | Fetch a single item              |
| POST   | `/inventory`             | Create a new item                |
| PATCH  | `/inventory/<id>`        | Update an item (e.g. price/stock)|
| DELETE | `/inventory/<id>`        | Delete an item                   |
| GET    | `/inventory/search?name=` | Search local inventory by name  |

**Create item example (POST /inventory)**
```json
{
  "name": "Organic Almond Milk",
  "brand": "Silk",
  "price": 3.49,
  "quantity": 25
}
```

**Update item example (PATCH /inventory/1)**
```json
{
  "price": 3.99,
  "quantity": 40
}
```

### External API (OpenFoodFacts)

| Method | Endpoint                       | Description                                   |
|--------|--------------------------------|------------------------------------------------|
| GET    | `/external/barcode/<barcode>`  | Look up a product on OpenFoodFacts by barcode  |
| GET    | `/external/search?name=`       | Search OpenFoodFacts by product name           |
| POST   | `/external/import`             | Fetch a product from OpenFoodFacts and add it directly to the inventory array |

**Import example (POST /external/import)**
```json
{
  "barcode": "3017620422003",
  "price": 4.50,
  "quantity": 10
}
```
or
```json
{
  "name": "peanut butter",
  "price": 5.00,
  "quantity": 12
}
```

## CLI Usage

Running `python cli.py` (with `app.py` already running) shows a menu:

```
=== Inventory Management CLI ===
1. View all inventory
2. View single item
3. Add new item (manual)
4. Update item (price/stock)
5. Delete item
6. Find product on external API (OpenFoodFacts) + optionally import
7. Exit
```

Example flow to import a product from OpenFoodFacts:
1. Choose option `6`.
2. Choose `1` (barcode) or `2` (name) and enter your search term.
3. The matching product details print to the screen.
4. Answer `y` to import it, then optionally set a price and quantity.
5. The item is added to the inventory via `POST /external/import`.

## Running Tests

```bash
pytest -v
```

Tests cover:
- All CRUD endpoints (success and error cases)
- Local inventory search
- External API lookup/search/import routes, with OpenFoodFacts HTTP calls
  mocked via `unittest.mock`
- CLI functions (input/output mocked, HTTP calls mocked)

## Error Handling

- Missing required fields return `400` with an `error` message.
- Unknown item ids return `404`.
- External API/network failures return `502` with an `error` message rather
  than raising an unhandled exception.

## Data Model

Each inventory item is a dict with the following shape:

```json
{
  "id": 1,
  "name": "Organic Almond Milk",
  "brand": "Silk",
  "barcode": "3017620422003",
  "ingredients": "Filtered water, almonds, cane sugar",
  "category": "Plant-based beverages",
  "price": 3.49,
  "quantity": 25
}
```

## Notes

- Storage is in-memory (a Python list) and resets when the server restarts;
  this simulates a database for the purposes of this lab.
- Flask debug mode is enabled in `app.py` for easier local development —
  disable it before any production deployment.
