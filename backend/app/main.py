"""FinAlly FastAPI application.

Wires together the market data subsystem (app/market), the database
subsystem (app/db), and this package's own portfolio/watchlist/health
routes. See planning/PLAN.md §3, §8.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.api.portfolio import router as portfolio_router
from app.api.watchlist import router as watchlist_router
from app.db import ensure_initialized
from app.db.init import DEFAULT_WATCHLIST_TICKERS
from app.market import PriceCache, create_market_data_source, create_stream_router
from app.trading import record_snapshot

logger = logging.getLogger(__name__)

SNAPSHOT_INTERVAL_SECONDS = 30


async def _snapshot_loop(app: FastAPI) -> None:
    """Background task: record a portfolio snapshot every 30s (PLAN.md §7)."""
    while True:
        await asyncio.sleep(SNAPSHOT_INTERVAL_SECONDS)
        try:
            record_snapshot(app.state.price_cache, db_path=app.state.db_path)
        except Exception:  # pragma: no cover - defensive, keep the loop alive
            logger.exception("Failed to record portfolio snapshot")


def create_app(db_path: Path | str | None = None) -> FastAPI:
    """Application factory.

    ``db_path`` lets tests point the app at an isolated temp database
    instead of the real ``db/finally.db``.
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        ensure_initialized(app.state.db_path)

        app.state.market_source = create_market_data_source(app.state.price_cache)
        await app.state.market_source.start(list(DEFAULT_WATCHLIST_TICKERS))

        app.state.snapshot_task = asyncio.create_task(_snapshot_loop(app))
        app.state.market_task = app.state.snapshot_task

        try:
            yield
        finally:
            app.state.snapshot_task.cancel()
            await app.state.market_source.stop()

    app = FastAPI(title="FinAlly", lifespan=lifespan)
    app.state.db_path = db_path
    app.state.price_cache = PriceCache()

    app.include_router(create_stream_router(app.state.price_cache))
    app.include_router(portfolio_router)
    app.include_router(watchlist_router)
    app.include_router(chat_router)
    app.include_router(health_router)

    # Serve the Next.js static export (PLAN.md §3, §11). Mounted last so it
    # never shadows the /api/* routes above; `html=True` serves index.html
    # for directory requests and client-side routes.
    static_dir = Path(__file__).resolve().parent.parent / "static"
    if static_dir.is_dir():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app


app = create_app()
