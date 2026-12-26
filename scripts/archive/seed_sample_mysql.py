import os
import random
from dotenv import load_dotenv
import mysql.connector

load_dotenv()

conn = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", ""),
    database=os.getenv("MYSQL_DB", "ecommerce_ai"),
)
cursor = conn.cursor()

categories = ["Trousers", "Shirts", "Jackets", "Accessories"]
brands = ["UrbanFit", "CoreWear", "Atelier", "Metro"]

for i in range(1, 101):
    stock = random.choice([0, 3, 7, 15, 30, 50])
    status = "out_of_stock" if stock == 0 else ("low_stock" if stock <= 10 else "in_stock")
    price = round(random.uniform(799, 3499), 2)
    cursor.execute(
        """
        INSERT INTO products (external_id, name, brand, category, price, stock, status, rating)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          price = VALUES(price), stock = VALUES(stock), status = VALUES(status)
        """,
        (f"MOCK-P-{i}", f"Product #{i}", brands[i % len(brands)], categories[i % len(categories)], price, stock, status, 4.2),
    )

for i in range(1, 101):
    code = f"ORD2026{i:04d}"
    amount = round(random.uniform(999, 6999), 2)
    cursor.execute(
        """
        INSERT INTO orders (order_code, customer_ref, total_amount, payment_status, shipping_status)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          total_amount = VALUES(total_amount)
        """,
        (code, f"CUST-{i % 25 + 1}", amount, "paid", "delivered" if i % 3 else "processing"),
    )

conn.commit()
cursor.close()
conn.close()
print("Seeded 100 products and 100 orders into MySQL.")