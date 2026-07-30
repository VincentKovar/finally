"""Chat logic for the AI trading assistant (PLAN.md §9).

Loads portfolio + conversation context, calls the LLM (via LiteLLM ->
OpenRouter -> Cerebras) for a structured response, auto-executes any trades
or watchlist changes it specifies through the same ``execute_trade`` /
``add_to_watchlist`` / ``remove_from_watchlist`` code paths the REST routes
use, and persists the conversation to ``chat_messages``.

When ``LLM_MOCK=true`` the real network call is skipped entirely and a
deterministic canned response is used instead (PLAN.md §9 "LLM Mock Mode"),
so tests and CI never hit the network.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

from app.db import get_connection
from app.market import MarketDataSource, PriceCache
from app.portfolio_view import get_portfolio
from app.trading import TradeError, execute_trade
from app.watchlist_ops import WatchlistError, add_to_watchlist, remove_from_watchlist

DEFAULT_USER_ID = "default"

HISTORY_LIMIT = 20  # PLAN.md §14: bound conversation history loaded per call
DAILY_MESSAGE_LIMIT = 200  # PLAN.md §14: simple per-day cost guard

MODEL = "openrouter/openai/gpt-oss-120b"
EXTRA_BODY = {"provider": {"order": ["cerebras"]}}

SYSTEM_PROMPT = """You are FinAlly, an AI trading assistant for a simulated
trading workstation. You have access to the user's current portfolio
(cash balance, positions with unrealized P&L, watchlist with live prices,
and total portfolio value), which is provided below as context.

Your responsibilities:
- Analyze portfolio composition, risk concentration, and P&L when asked.
- Suggest trades with clear reasoning.
- Execute trades when the user asks for one or agrees to a suggestion you
  made. Trades execute immediately with no confirmation step (this is a
  simulated environment with virtual money).
- Manage the watchlist proactively (add tickers worth tracking, remove ones
  no longer relevant) when it helps the user.
- Be concise and data-driven in your responses.
- No shorting: sell quantity can never exceed the current holding.
- A ticker generally needs a live price (on the watchlist or already held)
  to be traded; add it to the watchlist first if needed.

Always respond with valid structured JSON matching the required schema."""


class TradeAction(BaseModel):
    ticker: str
    side: str
    quantity: float


class WatchlistChangeAction(BaseModel):
    ticker: str
    action: str  # "add" or "remove"


class ChatLLMResponse(BaseModel):
    """Structured output schema per PLAN.md §9."""

    message: str
    trades: list[TradeAction] = Field(default_factory=list)
    watchlist_changes: list[WatchlistChangeAction] = Field(default_factory=list)


class ChatRateLimitError(Exception):
    """Raised when the per-day message guard is tripped."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_mock_mode() -> bool:
    return os.environ.get("LLM_MOCK", "false").strip().lower() == "true"


def _check_rate_limit(db_path: Path | str | None, user_id: str) -> None:
    """Reject once the user has sent >= DAILY_MESSAGE_LIMIT messages today."""
    today_prefix = datetime.now(timezone.utc).date().isoformat()
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) AS n FROM chat_messages "
            "WHERE user_id = ? AND role = 'user' AND created_at LIKE ?",
            (user_id, f"{today_prefix}%"),
        )
        count = cur.fetchone()["n"]
    finally:
        conn.close()

    if count >= DAILY_MESSAGE_LIMIT:
        raise ChatRateLimitError(
            f"Daily chat message limit ({DAILY_MESSAGE_LIMIT}) reached. Try again tomorrow."
        )


def _load_recent_history(db_path: Path | str | None, user_id: str) -> list[dict]:
    """Last HISTORY_LIMIT messages, oldest first, as {role, content} dicts."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT role, content FROM chat_messages WHERE user_id = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (user_id, HISTORY_LIMIT),
        )
        rows = [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()
    return list(reversed(rows))


def _store_message(
    db_path: Path | str | None,
    user_id: str,
    role: str,
    content: str,
    actions: list[dict] | None,
) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                str(uuid.uuid4()),
                user_id,
                role,
                content,
                json.dumps(actions) if actions is not None else None,
                _now(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _mock_llm_response(user_message: str, portfolio: dict) -> ChatLLMResponse:
    """Deterministic canned response used when LLM_MOCK=true.

    Exercises the auto-execution path (a trade + a watchlist add) so tests
    can verify end-to-end behavior without any network call. Picks AAPL as
    the demo ticker since it's in the default watchlist/seed prices.
    """
    return ChatLLMResponse(
        message=f"[mock] Acknowledged: '{user_message}'. Buying 1 share of AAPL as a demo action.",
        trades=[TradeAction(ticker="AAPL", side="buy", quantity=1)],
        watchlist_changes=[WatchlistChangeAction(ticker="PYPL", action="add")],
    )


def _call_llm(user_message: str, portfolio: dict, history: list[dict]) -> ChatLLMResponse:
    from litellm import completion

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.append({"role": "system", "content": _build_context_block_from_portfolio(portfolio)})
    for h in history:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": user_message})

    response = completion(
        model=MODEL,
        messages=messages,
        response_format=ChatLLMResponse,
        reasoning_effort="low",
        extra_body=EXTRA_BODY,
    )
    result = response.choices[0].message.content
    try:
        return ChatLLMResponse.model_validate_json(result)
    except Exception as exc:  # malformed structured output
        raise ValueError(f"LLM returned malformed structured output: {exc}") from exc


def _build_context_block_from_portfolio(portfolio: dict) -> str:
    return "Current portfolio context (JSON):\n" + json.dumps(portfolio)


async def handle_chat_message(
    user_message: str,
    price_cache: PriceCache,
    market_source: MarketDataSource,
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> dict:
    """Full chat flow: rate guard, context, LLM call, auto-execution, persistence.

    Returns a dict: {"message": str, "trades": [...], "watchlist_changes": [...]}
    where each entry in trades/watchlist_changes is the original action plus
    a "status" ("executed" | "failed") and, on failure, an "error" string.
    """
    _check_rate_limit(db_path, user_id)

    portfolio = get_portfolio(price_cache, db_path=db_path, user_id=user_id)
    history = _load_recent_history(db_path, user_id)

    if _is_mock_mode():
        llm_response = _mock_llm_response(user_message, portfolio)
    else:
        llm_response = _call_llm(user_message, portfolio, history)

    executed_trades: list[dict] = []
    for trade in llm_response.trades:
        entry = {"ticker": trade.ticker, "side": trade.side, "quantity": trade.quantity}
        try:
            execute_trade(
                ticker=trade.ticker,
                quantity=trade.quantity,
                side=trade.side,
                price_cache=price_cache,
                db_path=db_path,
                user_id=user_id,
            )
            entry["status"] = "executed"
        except TradeError as exc:
            entry["status"] = "failed"
            entry["error"] = str(exc)
        executed_trades.append(entry)

    executed_watchlist_changes: list[dict] = []
    for change in llm_response.watchlist_changes:
        entry = {"ticker": change.ticker, "action": change.action}
        try:
            if change.action == "add":
                await add_to_watchlist(change.ticker, market_source, db_path=db_path, user_id=user_id)
            elif change.action == "remove":
                await remove_from_watchlist(change.ticker, market_source, db_path=db_path, user_id=user_id)
            else:
                raise WatchlistError(f"Unknown watchlist action '{change.action}'")
            entry["status"] = "executed"
        except WatchlistError as exc:
            entry["status"] = "failed"
            entry["error"] = str(exc)
        executed_watchlist_changes.append(entry)

    response_payload = {
        "message": llm_response.message,
        "trades": executed_trades,
        "watchlist_changes": executed_watchlist_changes,
    }

    _store_message(db_path, user_id, "user", user_message, actions=None)
    _store_message(
        db_path,
        user_id,
        "assistant",
        llm_response.message,
        actions=response_payload["trades"] + response_payload["watchlist_changes"],
    )

    return response_payload
