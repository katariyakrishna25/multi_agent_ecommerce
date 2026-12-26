from langchain.tools import tool
from backend.mysql_db import get_mysql_cursor


def _row_to_product_dict(row: dict) -> dict:
    stock = int(row.get("stock") or 0)
    return {
        "id": str(row.get("id")),
        "external_id": row.get("external_id"),
        "name": row.get("name"),
        "brand": row.get("brand"),
        "category": row.get("category"),
        "description": row.get("description"),
        "price": float(row.get("price") or 0),
        "discount": float(row.get("discount") or 0),
        "stock": stock,
        "status": row.get("status") or ("out_of_stock" if stock <= 0 else "in_stock"),
        "rating": float(row["rating"]) if row.get("rating") is not None else None,
        "image": row.get("image_url"),
        "is_active": int(row.get("is_active") or 0),
    }


def get_all_products(include_inactive: bool = False, limit: int | None = None) -> list[dict]:
    sql = """
        SELECT id, external_id, name, brand, category, description,
               price, discount, stock, status, rating, image_url, is_active
        FROM products
    """
    params: list = []
    if not include_inactive:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY id ASC"
    if limit is not None:
        sql += " LIMIT %s"
        params.append(max(1, int(limit)))

    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(sql, params)
        rows = cursor.fetchall()

    return [_row_to_product_dict(r) for r in rows]


def get_products_by_id(product_id) -> dict | None:
    target = str(product_id).strip()
    with get_mysql_cursor(dictionary=True) as (cursor, _):
        if target.isdigit():
            cursor.execute(
                """
                SELECT id, external_id, name, brand, category, description,
                       price, discount, stock, status, rating, image_url, is_active
                FROM products
                WHERE is_active = 1 AND (id = %s OR external_id = %s)
                LIMIT 1
                """,
                (int(target), target),
            )
        else:
            cursor.execute(
                """
                SELECT id, external_id, name, brand, category, description,
                       price, discount, stock, status, rating, image_url, is_active
                FROM products
                WHERE is_active = 1 AND external_id = %s
                LIMIT 1
                """,
                (target,),
            )
        row = cursor.fetchone()

    return _row_to_product_dict(row) if row else None


@tool
def search_product(category: str):
    """Search active products by category."""
    pattern = f"%{category.strip()}%"
    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(
            """
            SELECT id, external_id, name, brand, category, description,
                   price, discount, stock, status, rating, image_url, is_active
            FROM products
            WHERE is_active = 1 AND LOWER(category) LIKE LOWER(%s)
            ORDER BY id ASC
            """,
            (pattern,),
        )
        rows = cursor.fetchall()

    return [_row_to_product_dict(r) for r in rows]


@tool
def search_by_product_name(name: str):
    """Search active products by name or brand."""
    pattern = f"%{name.strip()}%"
    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(
            """
            SELECT id, external_id, name, brand, category, description,
                   price, discount, stock, status, rating, image_url, is_active
            FROM products
            WHERE is_active = 1
              AND (LOWER(name) LIKE LOWER(%s) OR LOWER(brand) LIKE LOWER(%s))
            ORDER BY id ASC
            """,
            (pattern, pattern),
        )
        rows = cursor.fetchall()

    return [_row_to_product_dict(r) for r in rows]


@tool
def list_all_products(limit: int = 25):
    """Return a list of active products stored in MySQL."""
    products = get_all_products(include_inactive=False, limit=max(1, min(int(limit), 100)))
    if not products:
        return {"message": "No products found"}
    return products