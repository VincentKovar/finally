"""Tests for app.db: schema creation, lazy init, seed data, constraints."""

import sqlite3
import uuid

import pytest

from app.db.connection import get_connection
from app.db.init import (
    DEFAULT_CASH_BALANCE,
    DEFAULT_USER_ID,
    DEFAULT_WATCHLIST_TICKERS,
    ensure_initialized,
)
from app.db.rounding import round_money, round_quantity
from app.db.schema import TABLE_NAMES, create_schema
from app.market.seed_prices import SEED_PRICES


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "finally.db"


def test_create_schema_creates_all_tables(db_path):
    conn = get_connection(db_path)
    try:
        create_schema(conn)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        names = {row["name"] for row in cur.fetchall()}
        for table in TABLE_NAMES:
            assert table in names
    finally:
        conn.close()


def test_create_schema_is_idempotent(db_path):
    conn = get_connection(db_path)
    try:
        create_schema(conn)
        create_schema(conn)  # should not raise
    finally:
        conn.close()


def test_ensure_initialized_creates_file_and_seeds(db_path):
    assert not db_path.exists()
    ensure_initialized(db_path)
    assert db_path.exists()

    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users_profile WHERE id = ?", (DEFAULT_USER_ID,))
        row = cur.fetchone()
        assert row is not None
        assert row["cash_balance"] == pytest.approx(DEFAULT_CASH_BALANCE)

        cur.execute("SELECT ticker FROM watchlist WHERE user_id = ?", (DEFAULT_USER_ID,))
        tickers = {r["ticker"] for r in cur.fetchall()}
        assert tickers == set(DEFAULT_WATCHLIST_TICKERS)
        assert tickers == set(SEED_PRICES.keys())
        assert len(tickers) == 10
    finally:
        conn.close()


def test_ensure_initialized_is_idempotent_only_seeds_once(db_path):
    ensure_initialized(db_path)
    ensure_initialized(db_path)  # second call should not re-seed / duplicate

    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) AS n FROM users_profile")
        assert cur.fetchone()["n"] == 1

        cur.execute("SELECT COUNT(*) AS n FROM watchlist")
        assert cur.fetchone()["n"] == 10
    finally:
        conn.close()


def test_watchlist_unique_constraint_per_user(db_path):
    ensure_initialized(db_path)
    conn = get_connection(db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO watchlist (id, user_id, ticker, added_at) "
                "VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, "AAPL", "2026-01-01T00:00:00Z"),
            )
            conn.commit()
    finally:
        conn.close()


def test_positions_unique_constraint_per_user(db_path):
    ensure_initialized(db_path)
    conn = get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), DEFAULT_USER_ID, "AAPL", 10.0, 190.0, "2026-01-01T00:00:00Z"),
        )
        conn.commit()

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, "AAPL", 5.0, 195.0, "2026-01-01T00:00:01Z"),
            )
            conn.commit()
    finally:
        conn.close()


def test_trades_side_check_constraint(db_path):
    ensure_initialized(db_path)
    conn = get_connection(db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, "AAPL", "short", 1.0, 190.0, "2026-01-01T00:00:00Z"),
            )
            conn.commit()
    finally:
        conn.close()


def test_chat_messages_role_check_constraint(db_path):
    ensure_initialized(db_path)
    conn = get_connection(db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, "system", "hi", None, "2026-01-01T00:00:00Z"),
            )
            conn.commit()
    finally:
        conn.close()


def test_round_money_rounds_to_two_decimals():
    assert round_money(10.005001) == 10.01 or round_money(10.005001) == 10.0
    assert round_money(9.999) == 10.0
    assert round_money(190.1234) == 190.12


def test_round_quantity_rounds_to_six_decimals():
    assert round_quantity(1.1234567) == 1.123457
    assert round_quantity(2.0) == 2.0
