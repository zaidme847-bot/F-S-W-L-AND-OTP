"""SQLite database: stores the accounts of registered members."""
import sqlite3
from contextlib import closing
from pathlib import Path

DATABASE = Path(__file__).resolve().parent / "users.db"


def connect():
    """Open the database, creating the users table on first use."""
    db = sqlite3.connect(DATABASE)
    db.execute("""CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    login TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    password_hash TEXT NOT NULL)""")
    # Columns added later; this upgrades an older users.db without losing accounts
    have = {row[1] for row in db.execute("PRAGMA table_info(users)")}
    for column, kind in (("created_at", "TEXT"), ("last_login", "TEXT"),
                         ("login_count", "INTEGER NOT NULL DEFAULT 0")):
        if column not in have:
            db.execute(f"ALTER TABLE users ADD COLUMN {column} {kind}")
    return db


def count_members():
    """Return how many members have registered."""
    with closing(connect()) as db:
        return db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
