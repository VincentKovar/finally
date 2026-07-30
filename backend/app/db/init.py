"""Lazy database initialization and default seed data.

On first use, the backend checks whether the SQLite database file/tables
exist; if not, it creates the schema and seeds default data. This means
fresh Docker volumes start with a clean, seeded database automatically —
no separate migration step, no manual setup. See planning/PLAN.md §7.
"""

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .connection import get_connection
from .rounding import round_money
from .schema import TABLE_NAMES, create_schema

# Reuse the market subsystem's canonical ticker list rather than
# duplicating it (see app/market/seed_prices.py).
from app.market.seed_prices import SEED_PRICES

DEFAULT_USER_ID = "default"
DEFAULT_CASH_BALANCE = 10000.0

# Default watchlist is exactly the market simulator's seeded tickers.
DEFAULT_WATCHLIST_TICKERS = list(SEED_PRICES.keys())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _tables_exist(conn: sqlite3.Connection) -> bool:
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ({})".format(
            ",".join("?" for _ in TABLE_NAMES)
        ),
        TABLE_NAMES,
    )
    existing = {row["name"] for row in cur.fetchall()}
    return existing == set(TABLE_NAMES)


def _is_seeded(conn: sqlite3.Connection) -> bool:
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM users_profile WHERE id = ?", (DEFAULT_USER_ID,)
    )
    return cur.fetchone() is not None


def _seed_default_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    now = _now()

    cur.execute(
        "INSERT INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
        (DEFAULT_USER_ID, round_money(DEFAULT_CASH_BALANCE), now),
    )

    for ticker in DEFAULT_WATCHLIST_TICKERS:
        cur.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), DEFAULT_USER_ID, ticker, now),
        )

    conn.commit()


def ensure_initialized(db_path: Path | str | None = None) -> None:
    """Ensure the schema exists and default data is seeded.

    Idempotent: safe to call on every backend startup / request. Creates
    tables if missing, and seeds the default user + watchlist only if
    the default user row does not already exist.
    """
    conn = get_connection(db_path)
    try:
        if not _tables_exist(conn):
            create_schema(conn)

        if not _is_seeded(conn):
            _seed_default_data(conn)
    finally:
        conn.close()
