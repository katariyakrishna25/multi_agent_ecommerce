import os
from contextlib import contextmanager
import mysql.connector


@contextmanager
def get_mysql_cursor(dictionary: bool = True):
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", "Krishna"),
        database=os.getenv("MYSQL_DB", "ecommerce_ai"),
    )
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield cursor, conn
    finally:
        cursor.close()
        conn.close()