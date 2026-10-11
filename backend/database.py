import sqlite3
import os
import hashlib

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "family.db")


def get_connection():
    """Get a SQLite connection with row factory set."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # Better concurrency
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS groceries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            checked INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS piggy_banks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            balance REAL DEFAULT 0.0,
            interest_rate REAL DEFAULT 0.01
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            assigned_to TEXT,
            completed INTEGER DEFAULT 0,
            week INTEGER
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pin (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            pin_hash TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vacation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            date TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Seed default piggy banks if empty
    cursor.execute("SELECT COUNT(*) FROM piggy_banks")
    if cursor.fetchone()[0] == 0:
        for name in ["caylee", "sarah"]:
            cursor.execute(
                "INSERT INTO piggy_banks (name, balance) VALUES (?, 0.0)",
                (name,)
            )

    # Set default PIN if not set (PIN = "1234" — change this later via API!)
    cursor.execute("SELECT COUNT(*) FROM pin")
    if cursor.fetchone()[0] == 0:
        pin_hash = hashlib.sha256("1234".encode()).hexdigest()
        cursor.execute("INSERT INTO pin (id, pin_hash) VALUES (1, ?)", (pin_hash,))

    conn.commit()
    conn.close()
