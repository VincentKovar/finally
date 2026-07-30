"""HTTP-level tests for the portfolio/watchlist/health routers.

Builds a FastAPI app directly (bypassing lifespan's real market source
startup) and overrides the price_cache/market_source/db_path dependencies
with test doubles, so no background simulator task or real db is touched.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.health import router as health_router
from app.api.portfolio import router as portfolio_router
from app.api.watchlist import router as watchlist_router
from app.deps import get_db_path, get_market_source, get_price_cache
from app.market import create_stream_router
from tests.api.conftest import FakeMarketSource, insert_position


def make_client(db_path, price_cache) -> TestClient:
    app = FastAPI()
    app.include_router(create_stream_router(price_cache))
    app.include_router(portfolio_router)
    app.include_router(watchlist_router)
    app.include_router(health_router)

    market_source = FakeMarketSource(price_cache)
    app.state.market_source = market_source
    app.state.market_task = None  # no background task in this test app

    app.dependency_overrides[get_price_cache] = lambda: price_cache
    app.dependency_overrides[get_market_source] = lambda: market_source
    app.dependency_overrides[get_db_path] = lambda: db_path

    return TestClient(app)


def test_get_portfolio_empty(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.get("/api/portfolio")
    assert resp.status_code == 200
    body = resp.json()
    assert body["cash_balance"] == 10000.0
    assert body["positions"] == []
    assert body["total_value"] == 10000.0


def test_get_portfolio_with_position_computes_pnl(db_path, price_cache):
    insert_position(db_path, "AAPL", 10, 150.0)
    client = make_client(db_path, price_cache)
    resp = client.get("/api/portfolio")
    body = resp.json()
    pos = body["positions"][0]
    assert pos["ticker"] == "AAPL"
    assert pos["current_price"] == 190.0
    assert pos["unrealized_pnl"] == 400.0  # (190-150)*10
    assert body["total_value"] == 10000.0 + 1900.0


def test_trade_buy_success(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 5, "side": "buy"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["position_quantity"] == 5
    assert body["cash_balance"] == 10000.0 - 950.0


def test_trade_insufficient_cash_returns_400(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.post(
        "/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1000, "side": "buy"}
    )
    assert resp.status_code == 400
    assert "Insufficient cash" in resp.json()["detail"]


def test_trade_short_selling_rejected_returns_400(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "sell"})
    assert resp.status_code == 400
    assert "Insufficient shares" in resp.json()["detail"]


def test_trade_unknown_ticker_returns_400(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.post("/api/portfolio/trade", json={"ticker": "ZZZZ", "quantity": 1, "side": "buy"})
    assert resp.status_code == 400


def test_portfolio_history_after_trade(db_path, price_cache):
    client = make_client(db_path, price_cache)
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "buy"})
    resp = client.get("/api/portfolio/history")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_get_watchlist_returns_seeded_tickers(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.get("/api/watchlist")
    assert resp.status_code == 200
    tickers = {row["ticker"] for row in resp.json()}
    assert "AAPL" in tickers
    assert len(tickers) == 10


def test_add_and_remove_watchlist_ticker(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.post("/api/watchlist", json={"ticker": "PYPL"})
    assert resp.status_code == 200
    assert resp.json()["ticker"] == "PYPL"

    resp = client.delete("/api/watchlist/PYPL")
    assert resp.status_code == 200
    assert resp.json()["kept_live"] is False


def test_add_duplicate_watchlist_ticker_returns_400(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.post("/api/watchlist", json={"ticker": "AAPL"})
    assert resp.status_code == 400


def test_health_ok(db_path, price_cache):
    client = make_client(db_path, price_cache)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["db_ok"] is True
