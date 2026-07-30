"""Chat route: POST /api/chat (PLAN.md §8, §9)."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.chat_service import ChatRateLimitError, handle_chat_message
from app.deps import get_db_path, get_market_source, get_price_cache
from app.market import MarketDataSource, PriceCache

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str


@router.post("")
async def chat(
    body: ChatRequest,
    price_cache: PriceCache = Depends(get_price_cache),
    market_source: MarketDataSource = Depends(get_market_source),
    db_path: Path | str | None = Depends(get_db_path),
) -> dict:
    try:
        return await handle_chat_message(
            body.message,
            price_cache=price_cache,
            market_source=market_source,
            db_path=db_path,
        )
    except ChatRateLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
