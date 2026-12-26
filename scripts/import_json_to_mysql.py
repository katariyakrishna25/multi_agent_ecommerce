import json
import os
from pathlib import Path
from dotenv import load_dotenv
import mysql.connector
import requests

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env", override=True)

PRODUCTS_PATH = Path(os.getenv("PRODUCTS_JSON_PATH", BASE_DIR / "data/products.json"))
ORDERS_PATH = Path(os.getenv("ORDERS_JSON_PATH", BASE_DIR / "data/orders.json"))
PRODUCTS_API_URL = os.getenv("PRODUCTS_API_URL", "").strip()
ORDERS_API_URL = os.getenv("ORDERS_API_URL", "").strip()


def load_records(path: Path, api_url: str) -> list[dict]:
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))
    elif api_url:
        resp = requests.get(api_url, timeout=20)
        resp.raise_for_status()
        raw = resp.json()
    else:
        return []

    if isinstance(raw, dict):
        return (
            raw.get("items")
            or raw.get("data")
            or raw.get("products")
            or raw.get("orders")
            or []
        )
    return raw if isinstance(raw, list) else []


def parse_date(val):
    if not val:
        return None
    return str(val)[:10]


conn = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", ""),
    database=os.getenv("MYSQL_DB", "ecommerce_ai"),
)
cursor = conn.cursor(dictionary=True)

# 1. Import Products
products = load_records(PRODUCTS_PATH, PRODUCTS_API_URL)
product_sql = """
INSERT INTO products (
    external_id, name, brand, category, description,
    price, discount, stock, status, rating, image_url, is_active, created_at
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    name = VALUES(name),
    brand = VALUES(brand),
    category = VALUES(category),
    description = VALUES(description),
    price = VALUES(price),
    discount = VALUES(discount),
    stock = VALUES(stock),
    status = VALUES(status),
    rating = VALUES(rating),
    image_url = VALUES(image_url),
    is_active = VALUES(is_active)
"""

for p in products:
    stock = int(p.get("stock", 0) or 0)
    stock_status = (
        "out_of_stock" if stock <= 0 else ("low_stock" if stock <= 10 else "in_stock")
    )
    is_active = 1 if bool(p.get("status", True)) else 0
    created_date = parse_date(p.get("createdAt"))
    created_dt = f"{created_date} 00:00:00" if created_date else None

    cursor.execute(
        product_sql,
        (
            str(p.get("id")),
            (p.get("name") or "").strip(),
            (p.get("brand") or "Unknown").strip(),
            (p.get("category") or "Unknown").strip(),
            p.get("description"),
            float(p.get("price", 0) or 0),
            float(p.get("discount", 0) or 0),
            stock,
            stock_status,
            p.get("rating"),
            p.get("image"),
            is_active,
            created_dt,
        ),
    )

# 2. Import Orders + Order Items
orders = load_records(ORDERS_PATH, ORDERS_API_URL)
order_sql = """
INSERT INTO orders (
    order_code, customer_ref, customer_name, customer_email,
    total_amount, payment_method, payment_status, shipping_status,
    shipping_address, created_at, delivery_date
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    customer_name = VALUES(customer_name),
    customer_email = VALUES(customer_email),
    total_amount = VALUES(total_amount),
    payment_method = VALUES(payment_method),
    payment_status = VALUES(payment_status),
    shipping_status = VALUES(shipping_status),
    shipping_address = VALUES(shipping_address),
    delivery_date = VALUES(delivery_date)
"""

for o in orders:
    order_code = str(o.get("orderNumber") or o.get("id"))
    order_date = parse_date(o.get("orderDate"))
    order_dt = f"{order_date} 00:00:00" if order_date else None

    cursor.execute(
        order_sql,
        (
            order_code,
            o.get("customerEmail") or o.get("customerName"),
            o.get("customerName"),
            o.get("customerEmail"),
            float(o.get("totalAmount", 0) or 0),
            o.get("paymentMethod"),
            str(o.get("paymentStatus", "Pending")).lower(),
            str(o.get("orderStatus", "Processing")).lower(),
            o.get("shippingAddress"),
            order_dt,
            parse_date(o.get("deliveryDate")),
        ),
    )

    cursor.execute("SELECT id FROM orders WHERE order_code = %s", (order_code,))
    order_row = cursor.fetchone()
    if not order_row:
        continue
    order_id = order_row["id"]

    ext_prod_id = str(o.get("productId", ""))
    cursor.execute("SELECT id FROM products WHERE external_id = %s", (ext_prod_id,))
    prod_row = cursor.fetchone()

    if prod_row:
        qty = int(o.get("quantity", 1) or 1)
        unit_price = float(o.get("price", 0) or 0)
        cursor.execute(
            "SELECT id FROM order_items WHERE order_id = %s AND product_id = %s",
            (order_id, prod_row["id"]),
        )
        if not cursor.fetchone():
            cursor.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                VALUES (%s, %s, %s, %s)
                """,
                (order_id, prod_row["id"], qty, unit_price),
            )

conn.commit()
cursor.close()
conn.close()
print(f"Imported {len(products)} products and {len(orders)} orders into MySQL.")