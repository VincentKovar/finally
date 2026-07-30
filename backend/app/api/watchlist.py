"""Watchlist REST routes: GET/POST /api/watchlist, DELETE /api/watchlist/{ticker}."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_db_path, get_market_source, get_price_cache
from app.market import MarketDataSource, PriceCache
from app.watchlist_ops import WatchlistError, add_to_watchlist, get_watchlist, remove_from_watchlist

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


class WatchlistAddRequest(BaseModel):
    ticker: str


@router.get("")
def read_watchlist(
    price_cache: PriceCache = Depends(get_price_cache),
    db_path: Path | str | None = Depends(get_db_path),
) -> list[dict]:
    return get_watchlist(price_cache, db_path=db_path)


@router.post("")
async def create_watchlist_entry(
    body: WatchlistAddRequest,
    market_source: MarketDataSource = Depends(get_market_source),
    db_path: Path | str | None = Depends(get_db_path),
) -> dict:
    try:
        return await add_to_watchlist(body.ticker, market_source, db_path=db_path)
    except WatchlistError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{ticker}")
async def delete_watchlist_entry(
    ticker: str,
    market_source: MarketDataSource = Depends(get_market_source),
    db_path: Path | str | None = Depends(get_db_path),
) -> dict:
    try:
        return await remove_from_watchlist(ticker, market_source, db_path=db_path)
    except WatchlistError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
