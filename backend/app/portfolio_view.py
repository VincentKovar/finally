"""Plain-function portfolio valuation (read-only), reusable by routes/chat."""

from __future__ import annotations

from pathlib import Path

from app.db import get_connection, round_money
from app.market import PriceCache

DEFAULT_USER_ID = "default"


def get_portfolio(
    price_cache: PriceCache,
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> dict:
    """Current positions (joined with live prices), cash, total value, P&L."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT cash_balance FROM users_profile WHERE id = ?", (user_id,))
        row = cur.fetchone()
        cash_balance = row["cash_balance"] if row else 0.0

        cur.execute(
            "SELECT ticker, quantity, avg_cost FROM positions WHERE user_id = ? ORDER BY ticker",
            (user_id,),
        )
        positions = []
        total_market_value = 0.0
        total_unrealized_pnl = 0.0

        for r in cur.fetchall():
            current_price = price_cache.get_price(r["ticker"])
            market_value = (current_price * r["quantity"]) if current_price is not None else None
            cost_basis = r["avg_cost"] * r["quantity"]
            unrealized_pnl = (market_value - cost_basis) if market_value is not None else None
            pnl_percent = (
                round_money((unrealized_pnl / cost_basis) * 100)
                if unrealized_pnl is not None and cost_basis
                else None
            )

            if market_value is not None:
                total_market_value += market_value
                total_unrealized_pnl += unrealized_pnl

            positions.append(
                {
                    "ticker": r["ticker"],
                    "quantity": r["quantity"],
                    "avg_cost": round_money(r["avg_cost"]),
                    "current_price": round_money(current_price) if current_price is not None else None,
                    "unrealized_pnl": round_money(unrealized_pnl) if unrealized_pnl is not None else None,
                    "pnl_percent": pnl_percent,
                }
            )

        total_value = cash_balance + total_market_value

        return {
            "cash_balance": round_money(cash_balance),
            "positions": positions,
            "total_market_value": round_money(total_market_value),
            "total_unrealized_pnl": round_money(total_unrealized_pnl),
            "total_value": round_money(total_value),
        }
    finally:
        conn.close()


def get_history(
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> list[dict]:
    """portfolio_snapshots rows for the user, ordered oldest to newest."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, total_value, recorded_at FROM portfolio_snapshots "
            "WHERE user_id = ? ORDER BY recorded_at ASC",
            (user_id,),
        )
        return [
            {
                "id": r["id"],
                "total_value": r["total_value"],
                "recorded_at": r["recorded_at"],
            }
            for r in cur.fetchall()
        ]
    finally:
        conn.close()
