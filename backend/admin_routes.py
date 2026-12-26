import json
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from backend.auth import verify_admin_token
from backend.cache import get_cache
from backend.mysql_db import get_mysql_cursor

router = APIRouter(prefix="/api/admin", tags=["admin"])
cache = get_cache()


class TicketStatus(str, Enum):
    drafted_for_review = "drafted_for_review"
    in_progress = "in_progress"
    resolved = "resolved"


class ProductCreateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    brand: str = Field(default="Unknown", min_length=1, max_length=120)
    category: str = Field(default="Unknown", min_length=1, max_length=120)
    price: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    rating: float | None = Field(default=None, ge=0, le=5)


class StockUpdateIn(BaseModel):
    stock: int = Field(..., ge=0)


class TicketStatusIn(BaseModel):
    status: TicketStatus


def _write_audit(
    cursor,
    admin_id: str,
    action: str,
    target_type: str,
    target_id: str,
    before_val: str | None,
    after_val: str | None,
    ip: str | None,
):
    cursor.execute(
        """
        INSERT INTO admin_audit_logs
            (admin_user_id, action, target_type, target_id, before_json, after_json, ip_address)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (admin_id, action, target_type, target_id, before_val, after_val, ip),
    )


@router.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreateIn,
    request: Request,
    admin: dict = Depends(verify_admin_token),
):
    stock_status = (
        "out_of_stock"
        if payload.stock == 0
        else ("low_stock" if payload.stock <= 10 else "in_stock")
    )
    with get_mysql_cursor(dictionary=True) as (cursor, conn):
        cursor.execute(
            """
            INSERT INTO products (name, brand, category, price, stock, status, rating, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 1)
            """,
            (
                payload.name.strip(),
                payload.brand.strip(),
                payload.category.strip(),
                payload.price,
                payload.stock,
                stock_status,
                payload.rating,
            ),
        )
        product_id = cursor.lastrowid
        _write_audit(
            cursor,
            admin["id"],
            "PRODUCT_CREATE",
            "product",
            str(product_id),
            None,
            payload.model_dump_json(),
            request.client.host if request.client else None,
        )
        conn.commit()

    cache.invalidate_all()
    return {"id": product_id, "status": "created"}


@router.patch("/products/{product_id}/stock")
def update_stock(
    product_id: int,
    payload: StockUpdateIn,
    request: Request,
    admin: dict = Depends(verify_admin_token),
):
    stock_status = (
        "out_of_stock"
        if payload.stock == 0
        else ("low_stock" if payload.stock <= 10 else "in_stock")
    )
    with get_mysql_cursor(dictionary=True) as (cursor, conn):
        cursor.execute("SELECT id, stock, status FROM products WHERE id = %s", (product_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Product not found")

        before_json = json.dumps({"stock": row["stock"], "status": row["status"]})
        after_json = json.dumps({"stock": payload.stock, "status": stock_status})

        cursor.execute(
            "UPDATE products SET stock = %s, status = %s WHERE id = %s",
            (payload.stock, stock_status, product_id),
        )
        _write_audit(
            cursor,
            admin["id"],
            "STOCK_UPDATE",
            "product",
            str(product_id),
            before_json,
            after_json,
            request.client.host if request.client else None,
        )
        conn.commit()

    cache.invalidate_all()
    return {"id": product_id, "stock": payload.stock, "status": stock_status}


@router.patch("/tickets/{ticket_code}/status")
def update_ticket_status(
    ticket_code: str,
    payload: TicketStatusIn,
    request: Request,
    admin: dict = Depends(verify_admin_token),
):
    with get_mysql_cursor(dictionary=True) as (cursor, conn):
        cursor.execute(
            "SELECT ticket_code, status FROM support_tickets WHERE ticket_code = %s",
            (ticket_code,),
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Ticket not found")

        before_json = json.dumps({"status": row["status"]})
        after_json = json.dumps({"status": payload.status.value})

        cursor.execute(
            "UPDATE support_tickets SET status = %s WHERE ticket_code = %s",
            (payload.status.value, ticket_code),
        )
        _write_audit(
            cursor,
            admin["id"],
            "TICKET_STATUS",
            "support_ticket",
            ticket_code,
            before_json,
            after_json,
            request.client.host if request.client else None,
        )
        conn.commit()

    cache.invalidate_all()
    return {"ticket_code": ticket_code, "status": payload.status.value}


@router.get("/audit-logs")
def list_audit_logs(limit: int = 50, admin: dict = Depends(verify_admin_token)):
    limit = max(1, min(limit, 200))
    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(
            """
            SELECT id, admin_user_id, action, target_type, target_id,
                   before_json, after_json, ip_address, created_at
            FROM admin_audit_logs
            ORDER BY id DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cursor.fetchall()
    return {"items": rows}