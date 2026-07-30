"""Plain-function watchlist mutation logic.

Like ``app.trading``, these are importable/awaitable directly (not just via
HTTP) so the future LLM chat engineer can execute watchlist changes from
chat responses via the same code path as the REST routes.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.db import get_connection, round_money
from app.market import MarketDataSource, PriceCache

DEFAULT_USER_ID = "default"


class WatchlistError(ValueError):
    """Raised when a watchlist mutation fails validation."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_watchlist(
    price_cache: PriceCache,
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> list[dict]:
    """Watchlist tickers with latest prices from the cache."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT ticker, added_at FROM watchlist WHERE user_id = ? ORDER BY added_at",
            (user_id,),
        )
        result = []
        for r in cur.fetchall():
            update = price_cache.get(r["ticker"])
            result.append(
                {
                    "ticker": r["ticker"],
                    "added_at": r["added_at"],
                    "price": round_money(update.price) if update else None,
                    "change": update.change if update else None,
                    "change_percent": update.change_percent if update else None,
                    "direction": update.direction if update else None,
                }
            )
        return result
    finally:
        conn.close()


async def add_to_watchlist(
    ticker: str,
    market_source: MarketDataSource,
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> dict:
    """Add a ticker to the db watchlist and to the live market data source."""
    ticker = ticker.upper().strip()
    if not ticker:
        raise WatchlistError("Ticker must not be empty")

    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM watchlist WHERE user_id = ? AND ticker = ?", (user_id, ticker)
        )
        if cur.fetchone() is not None:
            raise WatchlistError(f"'{ticker}' is already on the watchlist")

        cur.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), user_id, ticker, _now()),
        )
        conn.commit()
    finally:
        conn.close()

    await market_source.add_ticker(ticker)
    return {"ticker": ticker}


async def remove_from_watchlist(
    ticker: str,
    market_source: MarketDataSource,
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> dict:
    """Remove a ticker from the watchlist table.

    Per PLAN.md §14: if the ticker has an open position, it is kept live in
    the price cache/market source regardless of watchlist membership, so P&L
    can still be computed for it.
    """
    ticker = ticker.upper().strip()

    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM watchlist WHERE user_id = ? AND ticker = ?", (user_id, ticker)
        )
        if cur.fetchone() is None:
            raise WatchlistError(f"'{ticker}' is not on the watchlist")

        cur.execute(
            "DELETE FROM watchlist WHERE user_id = ? AND ticker = ?", (user_id, ticker)
        )

        cur.execute(
            "SELECT 1 FROM positions WHERE user_id = ? AND ticker = ?", (user_id, ticker)
        )
        has_position = cur.fetchone() is not None
        conn.commit()
    finally:
        conn.close()

    if not has_position:
        await market_source.remove_ticker(ticker)

    return {"ticker": ticker, "kept_live": has_position}
