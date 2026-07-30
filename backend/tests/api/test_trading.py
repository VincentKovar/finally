"""Unit tests for app.trading.execute_trade (direct function calls, no HTTP)."""

from __future__ import annotations

import pytest

from app.db import get_connection
from app.trading import TradeError, execute_trade, record_snapshot
from tests.api.conftest import insert_position, set_cash


def test_buy_deducts_cash_and_creates_position(db_path, price_cache):
    result = execute_trade("AAPL", 10, "buy", price_cache, db_path=db_path)

    assert result["ticker"] == "AAPL"
    assert result["quantity"] == 10
    assert result["price"] == 190.0
    assert result["cash_balance"] == pytest.approx(10000.0 - 1900.0)
    assert result["position_quantity"] == 10
    assert result["position_avg_cost"] == 190.0

    conn = get_connection(db_path)
    trades = conn.execute("SELECT * FROM trades").fetchall()
    snapshots = conn.execute("SELECT * FROM portfolio_snapshots").fetchall()
    conn.close()
    assert len(trades) == 1
    assert trades[0]["side"] == "buy"
    assert len(snapshots) == 1


def test_buy_insufficient_cash_rejected(db_path, price_cache):
    set_cash(db_path, 100.0)
    with pytest.raises(TradeError, match="Insufficient cash"):
        execute_trade("AAPL", 10, "buy", price_cache, db_path=db_path)


def test_sell_without_position_rejected_no_shorting(db_path, price_cache):
    with pytest.raises(TradeError, match="Insufficient shares"):
        execute_trade("AAPL", 5, "sell", price_cache, db_path=db_path)


def test_sell_more_than_held_rejected(db_path, price_cache):
    insert_position(db_path, "AAPL", 5, 150.0)
    with pytest.raises(TradeError, match="Insufficient shares"):
        execute_trade("AAPL", 10, "sell", price_cache, db_path=db_path)


def test_sell_partial_reduces_position_and_adds_cash(db_path, price_cache):
    insert_position(db_path, "AAPL", 10, 150.0)
    set_cash(db_path, 5000.0)

    result = execute_trade("AAPL", 4, "sell", price_cache, db_path=db_path)

    assert result["cash_balance"] == pytest.approx(5000.0 + 4 * 190.0)
    assert result["position_quantity"] == 6
    # avg cost unchanged on a sell
    assert result["position_avg_cost"] == 150.0


def test_sell_all_deletes_position(db_path, price_cache):
    insert_position(db_path, "AAPL", 10, 150.0)

    result = execute_trade("AAPL", 10, "sell", price_cache, db_path=db_path)
    assert result["position_quantity"] == 0

    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM positions WHERE ticker = 'AAPL'"
    ).fetchone()
    conn.close()
    assert row is None


def test_buy_recomputes_weighted_average_cost(db_path, price_cache):
    insert_position(db_path, "AAPL", 10, 100.0)  # cost basis 1000
    set_cash(db_path, 100000.0)

    # buy 10 more at 190 -> cost basis 1000 + 1900 = 2900 over 20 shares = 145
    result = execute_trade("AAPL", 10, "buy", price_cache, db_path=db_path)
    assert result["position_quantity"] == 20
    assert result["position_avg_cost"] == pytest.approx(145.0)


def test_fractional_shares_supported(db_path, price_cache):
    result = execute_trade("AAPL", 0.5, "buy", price_cache, db_path=db_path)
    assert result["position_quantity"] == 0.5
    assert result["cash_balance"] == pytest.approx(10000.0 - 95.0)


def test_unknown_ticker_rejected(db_path, price_cache):
    with pytest.raises(TradeError, match="No live price"):
        execute_trade("ZZZZ", 1, "buy", price_cache, db_path=db_path)


def test_invalid_side_rejected(db_path, price_cache):
    with pytest.raises(TradeError, match="Invalid side"):
        execute_trade("AAPL", 1, "hold", price_cache, db_path=db_path)


def test_zero_or_negative_quantity_rejected(db_path, price_cache):
    with pytest.raises(TradeError):
        execute_trade("AAPL", 0, "buy", price_cache, db_path=db_path)
    with pytest.raises(TradeError):
        execute_trade("AAPL", -5, "buy", price_cache, db_path=db_path)


def test_record_snapshot_inserts_row(db_path, price_cache):
    record_snapshot(price_cache, db_path=db_path)
    conn = get_connection(db_path)
    rows = conn.execute("SELECT * FROM portfolio_snapshots").fetchall()
    conn.close()
    assert len(rows) == 1
    assert rows[0]["total_value"] == pytest.approx(10000.0)
