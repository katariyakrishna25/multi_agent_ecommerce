import json
import os
from pathlib import Path
from dotenv import load_dotenv
import mysql.connector
import requests

load_dotenv()

MOCK_BASE_URL = os.getenv("MOCK_API_URL", "http://127.0.0.1:8001")
PRODUCTS_FILE = Path(os.getenv("MOCK_PRODUCTS_FILE", "data/products.json"))
ORDERS_FILE = Path(os.getenv("MOCK_ORDERS_FILE", "data/orders.json"))


def load_records(url: str, fallback_file: Path):
    if fallback_file.exists():
        data = json.loads(fallback_file.read_text(encoding="utf-8"))
        return data.get("items", data.get("data", data))
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data.get("items", data.get("data", data))


conn = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", ""),
    database=os.getenv("MYSQL_DB", "ecommerce_ai"),
)
cursor = conn.cursor()

products = load_records(f"{MOCK_BASE_URL}/products", PRODUCTS_FILE)
product_sql = """
INSERT INTO products (external_id, name, brand, category, price, stock, status, rating)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
  name = VALUES(name),
  brand = VALUES(brand),
  category = VALUES(category),
  price = VALUES(price),
  stock = VALUES(stock),
  status = VALUES(status),
  rating = VALUES(rating)
"""
for p in products:
    stock = int(p.get("stock", 0))
    status = "out_of_stock" if stock <= 0 else ("low_stock" if stock <= 10 else "in_stock")
    cursor.execute(
        product_sql,
        (
            str(p.get("id")),
            p.get("name") or f"Product #{p.get('id')}",
            p.get("brand") or "Unknown",
            p.get("category") or "Unknown",
            float(p.get("price", 0)),
            stock,
            status,
            p.get("rating"),
        ),
    )

orders = load_records(f"{MOCK_BASE_URL}/orders", ORDERS_FILE)
order_sql = """
INSERT INTO orders (order_code, customer_ref, total_amount, payment_status, shipping_status)
VALUES (%s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
  total_amount = VALUES(total_amount),
  payment_status = VALUES(payment_status),
  shipping_status = VALUES(shipping_status)
"""
for o in orders:
    code = str(o.get("order_code") or o.get("id"))
    cursor.execute(
        order_sql,
        (
            code,
            str(o.get("customer_id") or ""),
            float(o.get("total_amount", o.get("amount", 0))),
            str(o.get("payment_status", "paid")),
            str(o.get("shipping_status", "delivered")),
        ),
    )

conn.commit()
cursor.close()
conn.close()
print(f"Imported {len(products)} products and {len(orders)} orders into MySQL.")