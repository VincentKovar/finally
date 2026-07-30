"""Portfolio REST routes: GET /api/portfolio, POST /api/portfolio/trade,
GET /api/portfolio/history.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.deps import get_db_path, get_price_cache
from app.market import PriceCache
from app.portfolio_view import get_history, get_portfolio
from app.trading import TradeError, execute_trade

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


class TradeRequest(BaseModel):
    ticker: str
    quantity: float = Field(gt=0)
    side: str


@router.get("")
def read_portfolio(
    price_cache: PriceCache = Depends(get_price_cache),
    db_path: Path | str | None = Depends(get_db_path),
) -> dict:
    return get_portfolio(price_cache, db_path=db_path)


@router.post("/trade")
def trade(
    body: TradeRequest,
    price_cache: PriceCache = Depends(get_price_cache),
    db_path: Path | str | None = Depends(get_db_path),
) -> dict:
    try:
        return execute_trade(
            ticker=body.ticker,
            quantity=body.quantity,
            side=body.side,
            price_cache=price_cache,
            db_path=db_path,
        )
    except TradeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/history")
def history(
    db_path: Path | str | None = Depends(get_db_path),
) -> list[dict]:
    return get_history(db_path=db_path)
