"""Fixtures for API-layer tests.

Uses a temp-file SQLite db (isolated from the real db/finally.db) and a
fake, non-async-background MarketDataSource so tests don't depend on the
GBM simulator's timing.
"""

from __future__ import annotations

import time
import uuid
from pathlib import Path

import pytest

from app.db import ensure_initialized, get_connection, round_money
from app.market import MarketDataSource, PriceCache


class FakeMarketSource(MarketDataSource):
    """In-memory market source with no background task — tests control prices directly."""

    def __init__(self, price_cache: PriceCache) -> None:
        self._cache = price_cache
        self._tickers: set[str] = set()

    async def start(self, tickers: list[str]) -> None:
        for t in tickers:
            await self.add_ticker(t)

    async def stop(self) -> None:
        pass

    async def add_ticker(self, ticker: str) -> None:
        self._tickers.add(ticker)
        if ticker not in self._cache:
            self._cache.update(ticker, 100.0)

    async def remove_ticker(self, ticker: str) -> None:
        self._tickers.discard(ticker)
        self._cache.remove(ticker)

    def get_tickers(self) -> list[str]:
        return sorted(self._tickers)


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "test.db"
    ensure_initialized(path)
    return path


@pytest.fixture
def price_cache() -> PriceCache:
    cache = PriceCache()
    cache.update("AAPL", 190.0, timestamp=time.time())
    cache.update("GOOGL", 175.0, timestamp=time.time())
    return cache


@pytest.fixture
def market_source(price_cache: PriceCache) -> FakeMarketSource:
    return FakeMarketSource(price_cache)


def set_cash(db_path: Path, amount: float) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = 'default'",
            (round_money(amount),),
        )
        conn.commit()
    finally:
        conn.close()


def insert_position(db_path: Path, ticker: str, quantity: float, avg_cost: float) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES (?, 'default', ?, ?, ?, datetime('now'))",
            (str(uuid.uuid4()), ticker, quantity, avg_cost),
        )
        conn.commit()
    finally:
        conn.close()
