"""
Database module — supports both SQLite (local dev) and PostgreSQL (production on Render).

Detection:
- If DATABASE_URL env var is set → PostgreSQL via psycopg2
- Otherwise → SQLite (local development)

Usage:
    from database import get_db, init_db

    with get_db() as db:
        cursor = db.execute("SELECT * FROM groceries").fetchall()

    init_db()  # Create tables and seed data
"""

import os
import hashlib
from contextlib import contextmanager

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
USE_POSTGRES = bool(DATABASE_URL) and (DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://"))

# ── SQL schema (separate for SQLite vs PostgreSQL) ──
SQLITE_SCHEMA = """
    CREATE TABLE IF NOT EXISTS groceries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        checked INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS piggy_banks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        balance REAL DEFAULT 0.0,
        interest_rate REAL DEFAULT 0.01
    );
    CREATE TABLE IF NOT EXISTS chores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        assigned_to TEXT,
        completed INTEGER DEFAULT 0,
        week INTEGER
    );
    CREATE TABLE IF NOT EXISTS pin (
        id INTEGER PRIMARY KEY CHECK(id = 1),
        pin_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS vacation (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        label TEXT NOT NULL,
        date TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
"""

POSTGRES_SCHEMA = """
    CREATE TABLE IF NOT EXISTS groceries (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        checked BOOLEAN DEFAULT FALSE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS piggy_banks (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        balance NUMERIC DEFAULT 0.0,
        interest_rate NUMERIC DEFAULT 0.01
    );
    CREATE TABLE IF NOT EXISTS chores (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        assigned_to TEXT,
        completed BOOLEAN DEFAULT FALSE,
        week INTEGER
    );
    CREATE TABLE IF NOT EXISTS pin (
        id INTEGER PRIMARY KEY CHECK(id = 1),
        pin_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS vacation (
        id SERIAL PRIMARY KEY,
        label TEXT NOT NULL,
        date TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
"""


@contextmanager
def get_db():
    """Context manager that yields a db handle with execute/commit/close."""
    if USE_POSTGRES:
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = False
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        class DB:
            def __init__(self):
                self.cursor = cursor
            def execute(self, sql, params=None):
                if params is not None:
                    clean = sql.replace("?", "%s") if USE_POSTGRES else sql
                    cursor.execute(clean, params)
                else:
                    clean = sql.replace("?", "%s") if USE_POSTGRES else sql
                    cursor.execute(clean)
                return cursor
            def commit(self):
                conn.commit()
            def close(self):
                conn.close()

    else:
        import sqlite3
        db_path = os.path.join(os.path.dirname(__file__), "..", "family.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        cursor = conn.cursor()

        class DB:
            def __init__(self):
                self.cursor = cursor
            def execute(self, sql, params=None):
                if params is not None:
                    cursor.execute(sql, params)
                else:
                    cursor.execute(sql)
                return cursor
            def commit(self):
                conn.commit()
            def close(self):
                conn.close()

    db = DB()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables, seed default piggy banks and PIN."""
    with get_db() as db:
        # Use the right schema for this database
        schema = POSTGRES_SCHEMA if USE_POSTGRES else SQLITE_SCHEMA
        # Execute each CREATE TABLE separately (SQLite limitation)
        for stmt in schema.strip().split(';'):
            stmt = stmt.strip()
            if stmt:
                db.execute(stmt)

        # Seed piggy banks
        db.execute("SELECT COUNT(*) FROM piggy_banks")
        count = db.cursor.fetchone()["count"] if USE_POSTGRES else db.cursor.fetchone()[0]
        if count == 0:
            db.execute("INSERT INTO piggy_banks (name, balance) VALUES (?, 0.0)", ("caylee",))
            db.execute("INSERT INTO piggy_banks (name, balance) VALUES (?, 0.0)", ("sarah",))

        # Set default PIN
        db.execute("SELECT COUNT(*) FROM pin")
        count = db.cursor.fetchone()["count"] if USE_POSTGRES else db.cursor.fetchone()[0]
        if count == 0:
            pin_hash = hashlib.sha256("1234".encode()).hexdigest()
            db.execute("INSERT INTO pin (id, pin_hash) VALUES (1, ?)", (pin_hash,))

        db.commit()


if __name__ == "__main__":
    init_db()
    print("Database initialized" + (" (PostgreSQL)" if USE_POSTGRES else " (SQLite)"))
