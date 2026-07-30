"""Unit tests for app.watchlist_ops (direct async function calls, no HTTP)."""

from __future__ import annotations

import pytest

from app.db import get_connection
from app.watchlist_ops import (
    WatchlistError,
    add_to_watchlist,
    get_watchlist,
    remove_from_watchlist,
)
from tests.api.conftest import insert_position


@pytest.mark.asyncio
async def test_add_to_watchlist_inserts_row_and_starts_ticker(db_path, market_source):
    result = await add_to_watchlist("PYPL", market_source, db_path=db_path)
    assert result == {"ticker": "PYPL"}

    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM watchlist WHERE ticker = 'PYPL'"
    ).fetchone()
    conn.close()
    assert row is not None
    assert "PYPL" in market_source.get_tickers()


@pytest.mark.asyncio
async def test_add_duplicate_ticker_rejected(db_path, market_source):
    await add_to_watchlist("PYPL", market_source, db_path=db_path)
    with pytest.raises(WatchlistError, match="already"):
        await add_to_watchlist("PYPL", market_source, db_path=db_path)


@pytest.mark.asyncio
async def test_remove_from_watchlist(db_path, market_source):
    await add_to_watchlist("PYPL", market_source, db_path=db_path)
    result = await remove_from_watchlist("PYPL", market_source, db_path=db_path)
    assert result == {"ticker": "PYPL", "kept_live": False}

    conn = get_connection(db_path)
    row = conn.execute("SELECT * FROM watchlist WHERE ticker = 'PYPL'").fetchone()
    conn.close()
    assert row is None
    assert "PYPL" not in market_source.get_tickers()


@pytest.mark.asyncio
async def test_remove_nonexistent_ticker_rejected(db_path, market_source):
    with pytest.raises(WatchlistError, match="not on the watchlist"):
        await remove_from_watchlist("ZZZZ", market_source, db_path=db_path)


@pytest.mark.asyncio
async def test_remove_ticker_with_open_position_kept_live(db_path, market_source):
    # AAPL is already seeded onto the default watchlist by ensure_initialized.
    await market_source.add_ticker("AAPL")
    insert_position(db_path, "AAPL", 5, 100.0)

    result = await remove_from_watchlist("AAPL", market_source, db_path=db_path)
    assert result["kept_live"] is True

    conn = get_connection(db_path)
    row = conn.execute("SELECT * FROM watchlist WHERE ticker = 'AAPL'").fetchone()
    conn.close()
    assert row is None
    # Still tracked by the market source since a position is open.
    assert "AAPL" in market_source.get_tickers()


def test_get_watchlist_includes_prices(db_path, price_cache):
    # db_path fixture already seeds the default watchlist (incl. AAPL) via ensure_initialized.
    result = get_watchlist(price_cache, db_path=db_path)
    entry = next(e for e in result if e["ticker"] == "AAPL")
    assert entry["price"] == 190.0
