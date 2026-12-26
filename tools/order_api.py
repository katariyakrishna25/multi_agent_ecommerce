from langchain.tools import tool
from backend.mysql_db import get_mysql_cursor


def _row_to_order_dict(row: dict, items: list[dict] | None = None) -> dict:
    first_item = (items or [{}])[0]
    order_code = str(row.get("order_code") or row.get("id"))
    order_date = str(row["created_at"]) if row.get("created_at") else None
    delivery_date = str(row["delivery_date"]) if row.get("delivery_date") else None

    return {
        "id": str(row.get("id")),
        "orderNumber": order_code,
        "order_code": order_code,
        "customerName": row.get("customer_name"),
        "customerEmail": row.get("customer_email"),
        "totalAmount": float(row.get("total_amount") or 0),
        "paymentMethod": row.get("payment_method"),
        "paymentStatus": row.get("payment_status"),
        "orderStatus": row.get("shipping_status"),
        "shippingAddress": row.get("shipping_address"),
        "orderDate": order_date,
        "deliveryDate": delivery_date,
        "productId": str(first_item["external_id"]) if first_item.get("external_id") else None,
        "quantity": int(first_item.get("quantity") or 0) if first_item else 0,
        "items": items or [],
    }


def _fetch_items_by_order_ids(cursor, order_ids: list[int]) -> dict[int, list[dict]]:
    if not order_ids:
        return {}
    placeholders = ", ".join(["%s"] * len(order_ids))
    cursor.execute(
        f"""
        SELECT oi.order_id, oi.product_id, oi.quantity, oi.unit_price,
               p.external_id, p.name AS product_name, p.brand
        FROM order_items oi
        LEFT JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id IN ({placeholders})
        """,
        order_ids,
    )
    grouped: dict[int, list[dict]] = {}
    for row in cursor.fetchall():
        grouped.setdefault(row["order_id"], []).append(row)
    return grouped


def get_all_orders(limit: int | None = None) -> list[dict]:
    sql = """
        SELECT id, order_code, customer_ref, customer_name, customer_email,
               total_amount, payment_method, payment_status, shipping_status,
               shipping_address, created_at, delivery_date
        FROM orders
        ORDER BY id DESC
    """
    params: list = []
    if limit is not None:
        sql += " LIMIT %s"
        params.append(max(1, int(limit)))

    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        order_ids = [r["id"] for r in rows]
        items_map = _fetch_items_by_order_ids(cursor, order_ids)

    return [_row_to_order_dict(r, items_map.get(r["id"], [])) for r in rows]


def get_order_by_id(order_id) -> dict | None:
    target = str(order_id).strip()
    with get_mysql_cursor(dictionary=True) as (cursor, _):
        if target.isdigit():
            cursor.execute(
                """
                SELECT id, order_code, customer_ref, customer_name, customer_email,
                       total_amount, payment_method, payment_status, shipping_status,
                       shipping_address, created_at, delivery_date
                FROM orders
                WHERE id = %s OR order_code = %s
                LIMIT 1
                """,
                (int(target), target),
            )
        else:
            cursor.execute(
                """
                SELECT id, order_code, customer_ref, customer_name, customer_email,
                       total_amount, payment_method, payment_status, shipping_status,
                       shipping_address, created_at, delivery_date
                FROM orders
                WHERE LOWER(order_code) = LOWER(%s)
                LIMIT 1
                """,
                (target,),
            )
        row = cursor.fetchone()
        if not row:
            return None
        items_map = _fetch_items_by_order_ids(cursor, [row["id"]])

    return _row_to_order_dict(row, items_map.get(row["id"], []))


@tool
def search_order(order_id: str):
    """Find an order using its order ID or order code."""
    order = get_order_by_id(order_id)
    if order is None:
        return {"message": "order not found"}
    return order


@tool
def search_order_by_number(order_number: str):
    """Find an order using its order number / order code."""
    order = get_order_by_id(order_number)
    if order is None:
        return {"message": f"order {order_number} not found"}
    return order


@tool
def list_all_orders(limit: int = 20):
    """Return a list of recent orders stored in MySQL."""
    orders = get_all_orders(limit=max(1, min(int(limit), 100)))
    if not orders:
        return {"messages": "no orders found"}
    return orders