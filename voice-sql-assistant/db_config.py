"""
MySQL connection handling + schema introspection.

Schema introspection is used to give the NL->SQL engine (whether Gemini
or the offline rule-based parser) context about table/column names, so
it can generate accurate queries instead of guessing.
"""

import os
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = int(os.environ.get("DB_PORT", 3306))
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "voice_sql_db")

_schema_cache = None


def get_connection():
    """Open a fresh MySQL connection using credentials from .env"""
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="gatha@20jun2005",
            database="voice_sql_db"
        )
        return conn
    except Error as e:
        raise ConnectionError(
            f"Could not connect to MySQL ({DB_HOST}:{DB_PORT}, db={DB_NAME}): {e}"
        )


def get_schema_context(force_refresh: bool = False) -> str:
    """
    Returns a plain-text description of all tables and columns in the
    configured database, e.g.:

        Table: employees
          - id (int)
          - name (varchar)
          - department (varchar)
          - salary (decimal)
          - joining_date (date)

    This text is fed to the NL->SQL engine as context so it knows what
    tables/columns actually exist.
    """
    global _schema_cache
    if _schema_cache is not None and not force_refresh:
        return _schema_cache

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s
        ORDER BY TABLE_NAME, ORDINAL_POSITION
    """, (DB_NAME,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    tables = {}
    for table_name, column_name, data_type in rows:
        tables.setdefault(table_name, []).append(f"{column_name} ({data_type})")

    lines = []
    for table, cols in tables.items():
        lines.append(f"Table: {table}")
        for c in cols:
            lines.append(f"  - {c}")

    _schema_cache = "\n".join(lines) if lines else "No tables found in the database."
    return _schema_cache
