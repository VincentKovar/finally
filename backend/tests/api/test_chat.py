"""Tests for the /api/chat route and chat_service logic.

Always run with LLM_MOCK=true so no network call is ever made — see
app.chat_service._is_mock_mode / _mock_llm_response.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.chat import router as chat_router
from app.chat_service import (
    DAILY_MESSAGE_LIMIT,
    ChatLLMResponse,
    ChatRateLimitError,
    TradeAction,
    WatchlistChangeAction,
    handle_chat_message,
)
from app.db import get_connection
from app.deps import get_db_path, get_market_source, get_price_cache
from tests.api.conftest import FakeMarketSource

pytestmark = pytest.mark.skipif(
    os.environ.get("LLM_MOCK", "false").strip().lower() != "true",
    reason="chat tests must run with LLM_MOCK=true to avoid network calls",
)


def make_client(db_path, price_cache) -> TestClient:
    app = FastAPI()
    app.include_router(chat_router)

    market_source = FakeMarketSource(price_cache)
    app.state.market_source = market_source

    app.dependency_overrides[get_price_cache] = lambda: price_cache
    app.dependency_overrides[get_market_source] = lambda: market_source
    app.dependency_overrides[get_db_path] = lambda: db_path

    return TestClient(app)


def insert_chat_message(db_path, role, content, created_at, actions=None):
    conn = get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
            "VALUES (?, 'default', ?, ?, ?, ?)",
            (str(uuid.uuid4()), role, content, json.dumps(actions) if actions else None, created_at),
        )
        conn.commit()
    finally:
        conn.close()


def test_chat_route_mock_mode_executes_trade_and_watchlist_change(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.post("/api/chat", json={"message": "buy some AAPL"})
    assert resp.status_code == 200
    body = resp.json()
    assert "message" in body
    assert len(body["trades"]) == 1
    assert body["trades"][0]["status"] == "executed"
    assert body["trades"][0]["ticker"] == "AAPL"
    assert len(body["watchlist_changes"]) == 1
    assert body["watchlist_changes"][0]["status"] == "executed"
    assert body["watchlist_changes"][0]["ticker"] == "PYPL"


def test_chat_persists_user_and_assistant_messages(db_path, price_cache):
    client = make_client(db_path, price_cache)
    client.post("/api/chat", json={"message": "hello there"})

    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT role, content, actions FROM chat_messages ORDER BY created_at"
        ).fetchall()
    finally:
        conn.close()

    assert len(rows) == 2
    assert rows[0]["role"] == "user"
    assert rows[0]["content"] == "hello there"
    assert rows[0]["actions"] is None
    assert rows[1]["role"] == "assistant"
    actions = json.loads(rows[1]["actions"])
    assert any(a["ticker"] == "AAPL" for a in actions)
    assert any(a["ticker"] == "PYPL" for a in actions)


def test_trade_failure_is_reported_as_failed_status(db_path, price_cache):
    # Insufficient cash: drain the account first via a huge buy isn't easy here,
    # so instead we point AAPL price absurdly high isn't available; simplest is
    # to zero out cash directly.
    conn = get_connection(db_path)
    try:
        conn.execute("UPDATE users_profile SET cash_balance = 0 WHERE id = 'default'")
        conn.commit()
    finally:
        conn.close()

    client = make_client(db_path, price_cache)
    resp = client.post("/api/chat", json={"message": "buy AAPL please"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["trades"][0]["status"] == "failed"
    assert "error" in body["trades"][0]


def test_watchlist_change_failure_reported(db_path, price_cache):
    # Pre-add PYPL so the mock's "add PYPL" action fails as a duplicate.
    conn = get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, 'default', 'PYPL', datetime('now'))",
            (str(uuid.uuid4()),),
        )
        conn.commit()
    finally:
        conn.close()

    client = make_client(db_path, price_cache)
    resp = client.post("/api/chat", json={"message": "track PYPL"})
    body = resp.json()
    assert body["watchlist_changes"][0]["status"] == "failed"
    assert "error" in body["watchlist_changes"][0]


def test_history_bounded_to_last_20_messages(db_path, price_cache):
    base = datetime.now(timezone.utc)
    for i in range(25):
        insert_chat_message(
            db_path, "user", f"msg-{i}", (base + timedelta(seconds=i)).isoformat()
        )

    from app.chat_service import _load_recent_history

    history = _load_recent_history(db_path, "default")
    assert len(history) == 20
    # Should be the most recent 20, oldest-first.
    assert history[0]["content"] == "msg-5"
    assert history[-1]["content"] == "msg-24"


def test_rate_limit_triggers_after_daily_limit(db_path, price_cache):
    now = datetime.now(timezone.utc)
    for i in range(DAILY_MESSAGE_LIMIT):
        insert_chat_message(db_path, "user", f"msg-{i}", now.isoformat())

    client = make_client(db_path, price_cache)
    resp = client.post("/api/chat", json={"message": "one more"})
    assert resp.status_code == 429


@pytest.mark.asyncio
async def test_handle_chat_message_rate_limit_raises_directly(db_path, price_cache):
    now = datetime.now(timezone.utc)
    for i in range(DAILY_MESSAGE_LIMIT):
        insert_chat_message(db_path, "user", f"msg-{i}", now.isoformat())

    market_source = FakeMarketSource(price_cache)
    with pytest.raises(ChatRateLimitError):
        await handle_chat_message(
            "hello", price_cache=price_cache, market_source=market_source, db_path=db_path
        )


def test_chat_llm_response_schema_parses_valid_json():
    payload = {
        "message": "Bought some AAPL for you.",
        "trades": [{"ticker": "AAPL", "side": "buy", "quantity": 2}],
        "watchlist_changes": [{"ticker": "PYPL", "action": "add"}],
    }
    parsed = ChatLLMResponse.model_validate_json(json.dumps(payload))
    assert parsed.message == "Bought some AAPL for you."
    assert parsed.trades == [TradeAction(ticker="AAPL", side="buy", quantity=2)]
    assert parsed.watchlist_changes == [WatchlistChangeAction(ticker="PYPL", action="add")]


def test_chat_llm_response_schema_defaults_empty_lists():
    parsed = ChatLLMResponse.model_validate_json(json.dumps({"message": "hi"}))
    assert parsed.trades == []
    assert parsed.watchlist_changes == []


def test_chat_llm_response_schema_rejects_malformed_json():
    with pytest.raises(Exception):
        ChatLLMResponse.model_validate_json("not json at all")


def test_chat_llm_response_schema_rejects_missing_message():
    with pytest.raises(Exception):
        ChatLLMResponse.model_validate_json(json.dumps({"trades": []}))
