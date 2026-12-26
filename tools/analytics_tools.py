import json
from langchain.tools import tool
from backend.mysql_db import get_mysql_cursor


@tool
def get_sales_summary() -> str:
    """Calculate total orders, total revenue, and order status breakdown from MySQL."""
    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(
            """
            SELECT COUNT(*) AS total_orders,
                   COALESCE(SUM(total_amount), 0) AS total_revenue
            FROM orders
            """
        )
        totals = cursor.fetchone() or {"total_orders": 0, "total_revenue": 0}

        if int(totals["total_orders"] or 0) == 0:
            return json.dumps({"message": "No orders available for analytics"})

        cursor.execute(
            """
            SELECT COALESCE(shipping_status, 'Unknown') AS status_key, COUNT(*) AS cnt
            FROM orders
            GROUP BY shipping_status
            """
        )
        orders_by_status = {r["status_key"]: int(r["cnt"]) for r in cursor.fetchall()}

        cursor.execute(
            """
            SELECT COALESCE(payment_status, 'Unknown') AS pay_key, COUNT(*) AS cnt
            FROM orders
            GROUP BY payment_status
            """
        )
        orders_by_payment_status = {r["pay_key"]: int(r["cnt"]) for r in cursor.fetchall()}

    return json.dumps(
        {
            "total_orders": int(totals["total_orders"]),
            "total_revenue": round(float(totals["total_revenue"] or 0), 2),
            "orders_by_status": orders_by_status,
            "orders_by_payment_status": orders_by_payment_status,
        }
    )


@tool
def get_inventory_summary(low_stock_threshold: int = 10) -> str:
    """Calculate active product count, category breakdown, and low-stock items from MySQL."""
    threshold = max(0, int(low_stock_threshold))

    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(
            """
            SELECT COUNT(*) AS total_products,
                   SUM(CASE WHEN stock <= 0 THEN 1 ELSE 0 END) AS out_of_stock_count,
                   SUM(
                       CASE WHEN name IS NULL OR TRIM(name) = ''
                                 OR brand IS NULL OR TRIM(brand) = ''
                                 OR category IS NULL OR TRIM(category) = ''
                       THEN 1 ELSE 0 END
                   ) AS missing_metadata_count
            FROM products
            WHERE is_active = 1
            """
        )
        summary = cursor.fetchone() or {}
        total_products = int(summary.get("total_products") or 0)
        if total_products == 0:
            return json.dumps({"message": "No products available for inventory analytics"})

        cursor.execute(
            """
            SELECT COALESCE(category, 'Unknown') AS category_key, COUNT(*) AS cnt
            FROM products
            WHERE is_active = 1
            GROUP BY category
            """
        )
        products_by_category = {r["category_key"]: int(r["cnt"]) for r in cursor.fetchall()}

        cursor.execute(
            """
            SELECT id, name, brand, category, stock
            FROM products
            WHERE is_active = 1 AND stock <= %s
            ORDER BY stock ASC, id ASC
            LIMIT 25
            """,
            (threshold,),
        )
        low_rows = cursor.fetchall()

        cursor.execute(
            """
            SELECT COUNT(*) AS low_stock_count
            FROM products
            WHERE is_active = 1 AND stock <= %s
            """,
            (threshold,),
        )
        low_count = int((cursor.fetchone() or {}).get("low_stock_count") or 0)

    low_stock_items = [
        {
            "id": r["id"],
            "name": r["name"] or f"Product #{r['id']}",
            "brand": r["brand"] or "Unknown",
            "category": r["category"] or "Unknown",
            "stock": int(r["stock"] or 0),
            "status": "out_of_stock" if int(r["stock"] or 0) <= 0 else "low_stock",
        }
        for r in low_rows
    ]

    return json.dumps(
        {
            "total_products": total_products,
            "products_by_category": products_by_category,
            "low_stock_threshold": threshold,
            "out_of_stock_count": int(summary.get("out_of_stock_count") or 0),
            "low_stock_count": low_count,
            "missing_metadata_count": int(summary.get("missing_metadata_count") or 0),
            "low_stock_items": low_stock_items,
        }
    )