"""
Database connection management for the Library Management System v3.

Centralizes all sqlite3 connection/cursor handling so the rest of the
application never talks to sqlite3 directly. Uses a context manager so
every caller gets automatic commit-on-success / rollback-on-error
transaction semantics.
"""

import sqlite3
import logging
from contextlib import contextmanager
from pathlib import Path

logger = logging.getLogger("library.database")

# Paths are computed relative to this file, never hard-coded absolute paths.
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "library.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def _row_factory(cursor, row):
    """Return rows as dict-like sqlite3.Row objects (access by column name)."""
    return sqlite3.Row(cursor, row)


def get_raw_connection():
    """
    Create a new sqlite3 connection with sane defaults:
    - row_factory for name-based column access
    - foreign_keys pragma ON (sqlite defaults this OFF per-connection)
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_connection():
    """
    Context manager yielding a connection wrapped in a transaction.

    Commits on clean exit, rolls back and re-raises on any exception.
    Use this for every multi-statement operation (e.g. borrow/return)
    so partial updates never survive a failure.
    """
    conn = get_raw_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        logger.exception("Transaction rolled back due to an error")
        raise
    finally:
        conn.close()


def init_db():
    """
    Initialize the database by creating tables from schema.sql if they
    do not already exist. Safe to call every time the app starts
    (reproducible initialization, no manual setup steps required).
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_PATH.read_text()
    conn = get_raw_connection()
    try:
        conn.executescript(schema_sql)
        conn.commit()
        logger.info("Database initialized at %s", DB_PATH)
    finally:
        conn.close()
