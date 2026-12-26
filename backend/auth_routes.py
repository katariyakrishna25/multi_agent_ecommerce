import bcrypt
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from backend.auth import create_access_token
from backend.mysql_db import get_mysql_cursor

router = APIRouter(prefix="/api/auth", tags=["Auth"])


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)


def _verify_password(plain_password: str, password_hash: str) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        return False


@router.post("/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    with get_mysql_cursor(dictionary=True) as (cursor, _):
        cursor.execute(
            """
            SELECT id, email, role, is_active, password_hash
            FROM users
            WHERE LOWER(email) = %s
            LIMIT 1
            """,
            (email,),
        )
        user = cursor.fetchone()

    if not user or not user.get("is_active", 1):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials or inactive account",
        )

    if not _verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials or inactive account",
        )

    role = str(user.get("role") or "customer").lower()
    token = create_access_token(user_id=str(user["id"]), role=role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": role,
    }