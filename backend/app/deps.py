"""FastAPI dependency accessors for app-wide shared state.

State (price cache, market data source, db path) lives on ``app.state``,
set up once in ``create_app``. Routes pull it out via these Depends
functions instead of touching globals, which also makes it easy for tests
to spin up isolated app instances with their own temp db_path.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import Request

from app.market import MarketDataSource, PriceCache


def get_price_cache(request: Request) -> PriceCache:
    return request.app.state.price_cache


def get_market_source(request: Request) -> MarketDataSource:
    return request.app.state.market_source


def get_db_path(request: Request) -> Path | str | None:
    return getattr(request.app.state, "db_path", None)
