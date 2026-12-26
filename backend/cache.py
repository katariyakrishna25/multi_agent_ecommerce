import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "query_cache.db"

_cache_instance: "QueryCache | None" = None


def get_cache() -> "QueryCache":
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = QueryCache(db_path=DB_PATH)
    return _cache_instance


DYNAMIC_HINTS = (
    "order", "ord", "track", "tracking", "status", "payment", "refund status",
    "revenue", "sales", "stock", "inventory", "low stock", "price", "discount",
    "mera", "my ", "today", "aaj", "live", "now", "latest",
)


def normalize_question(q: str) -> str:
    q = q.lower().strip()
    q = re.sub(r"[^\w\s]", " ", q)
    q = re.sub(r"\s+", " ", q)
    return q


def is_cacheable_question(question: str, role: str) -> bool:
    q = normalize_question(question)
    if role == "admin":
        return False  # Admin analytics/stock hamesha fresh
    if any(h in q for h in DYNAMIC_HINTS):
        return False
    return len(q.split()) >= 2


class QueryCache:
    def __init__(self, db_path: Path = DB_PATH, ttl_seconds: int = 86400):
        self.db_path = db_path
        self.ttl_seconds = ttl_seconds
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS response_cache (
                    cache_key TEXT PRIMARY KEY,
                    role TEXT NOT NULL,
                    normalized_q TEXT NOT NULL,
                    agent_used TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    hit_count INTEGER DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )

    def _make_key(self, question: str, role: str) -> str:
        norm = normalize_question(question)
        raw = f"{role.lower()}::{norm}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, question: str, role: str):
        if not is_cacheable_question(question, role):
            return None
        key = self._make_key(question, role)
        now = time.time()
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT answer, agent_used, created_at
                FROM response_cache
                WHERE cache_key = ? AND role = ?
                """,
                (key, role.lower()),
            ).fetchone()
            if not row:
                return None
            answer, agent_used, created_at = row
            if now - created_at > self.ttl_seconds:
                conn.execute("DELETE FROM response_cache WHERE cache_key = ?", (key,))
                return None
            conn.execute(
                """
                UPDATE response_cache
                SET hit_count = hit_count + 1, updated_at = ?
                WHERE cache_key = ?
                """,
                (now, key),
            )
            return {"answer": answer, "agent_used": agent_used, "cache_hit": True}

    def set(self, question: str, role: str, answer: str, agent_used: str):
        if not is_cacheable_question(question, role) or not answer.strip():
            return
        key = self._make_key(question, role)
        now = time.time()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO response_cache
                    (cache_key, role, normalized_q, agent_used, answer, hit_count, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    answer = excluded.answer,
                    agent_used = excluded.agent_used,
                    updated_at = excluded.updated_at
                """,
                (key, role.lower(), normalize_question(question), agent_used, answer, now, now),
            )

    def top_questions(self, limit: int = 10):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, normalized_q, agent_used, hit_count
                FROM response_cache
                ORDER BY hit_count DESC, updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {"role": r[0], "question": r[1], "agent_used": r[2], "hit_count": r[3]}
            for r in rows
        ]

    def invalidate_all(self):
        with self._connect() as conn:
            conn.execute("DELETE FROM response_cache")