"""SQLite connection management for the FinAlly database.

Per planning/PLAN.md §4/§7, the database lives at ``db/finally.db``
relative to the project root (the same path that gets volume-mounted in
Docker as ``/app/db``). No ORM — plain stdlib ``sqlite3``.
"""

import sqlite3
from pathlib import Path

# backend/app/db/connection.py -> parents[3] is the project root (finally/)
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DB_DIR = PROJECT_ROOT / "db"
DB_PATH = DB_DIR / "finally.db"


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Open a new SQLite connection.

    Ensures the parent directory exists, enables foreign key enforcement,
    and returns rows as ``sqlite3.Row`` for dict-like access.
    """
    path = Path(db_path) if db_path is not None else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
