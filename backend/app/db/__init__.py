"""Database subsystem for FinAlly.

Public API:
    get_connection    - Open a sqlite3 connection to db/finally.db
    ensure_initialized - Lazily create schema + seed data if needed
    round_money        - Round a currency/price value to 2 decimals
    round_quantity      - Round a share quantity to 6 decimals
"""

from .connection import DB_PATH, get_connection
from .init import ensure_initialized
from .rounding import round_money, round_quantity

__all__ = [
    "DB_PATH",
    "get_connection",
    "ensure_initialized",
    "round_money",
    "round_quantity",
]
