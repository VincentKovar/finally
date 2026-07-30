"""Plain-function trade execution logic.

Importable and callable without going through HTTP — this is deliberate so
the future LLM chat engineer can auto-execute trades from chat responses by
calling ``execute_trade`` directly, exactly the same code path the HTTP
route uses. See planning/PLAN.md §9.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.db import get_connection, round_money, round_quantity
from app.market import PriceCache

DEFAULT_USER_ID = "default"


class TradeError(ValueError):
    """Raised when a trade fails validation (bad ticker, insufficient cash/shares, etc.)."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def execute_trade(
    ticker: str,
    quantity: float,
    side: str,
    price_cache: PriceCache,
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> dict:
    """Execute a market order at the current cache price.

    Market orders only, instant fill, no fees. No shorting — sell quantity
    is capped/rejected if it exceeds the current position. Fractional
    shares are supported (rounded to 6dp); money values are rounded to 2dp.

    Raises:
        TradeError: on any validation failure (bad side/ticker/quantity,
            insufficient cash, insufficient shares).

    Returns:
        A dict describing the executed trade and updated balances:
        {"ticker", "side", "quantity", "price", "cash_balance",
         "position_quantity", "position_avg_cost"}
    """
    ticker = ticker.upper().strip()
    side = side.lower().strip()

    if side not in ("buy", "sell"):
        raise TradeError(f"Invalid side '{side}': must be 'buy' or 'sell'")

    quantity = round_quantity(quantity)
    if quantity <= 0:
        raise TradeError("Quantity must be greater than zero")

    price_update = price_cache.get(ticker)
    if price_update is None:
        raise TradeError(
            f"No live price available for '{ticker}' — it must be on the "
            "watchlist (or held as a position) before it can be traded"
        )
    price = round_money(price_update.price)

    conn = get_connection(db_path)
    try:
        cur = conn.cursor()

        cur.execute(
            "SELECT cash_balance FROM users_profile WHERE id = ?", (user_id,)
        )
        row = cur.fetchone()
        if row is None:
            raise TradeError("User profile not found")
        cash_balance = row["cash_balance"]

        cur.execute(
            "SELECT quantity, avg_cost FROM positions WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        )
        position_row = cur.fetchone()
        existing_qty = position_row["quantity"] if position_row else 0.0
        existing_avg_cost = position_row["avg_cost"] if position_row else 0.0

        now = _now()

        if side == "buy":
            cost = round_money(price * quantity)
            if cash_balance < cost:
                raise TradeError(
                    f"Insufficient cash: need {cost:.2f}, have {cash_balance:.2f}"
                )

            new_qty = round_quantity(existing_qty + quantity)
            new_total_cost = (existing_qty * existing_avg_cost) + cost
            new_avg_cost = round_money(new_total_cost / new_qty) if new_qty else 0.0

            new_cash = round_money(cash_balance - cost)

            cur.execute(
                "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
                (new_cash, user_id),
            )

            if position_row is None:
                cur.execute(
                    "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), user_id, ticker, new_qty, new_avg_cost, now),
                )
            else:
                cur.execute(
                    "UPDATE positions SET quantity = ?, avg_cost = ?, updated_at = ? "
                    "WHERE user_id = ? AND ticker = ?",
                    (new_qty, new_avg_cost, now, user_id, ticker),
                )

            result_qty = new_qty
            result_avg_cost = new_avg_cost

        else:  # sell
            if position_row is None or quantity > existing_qty:
                raise TradeError(
                    f"Insufficient shares: trying to sell {quantity}, "
                    f"but only hold {existing_qty}"
                )

            proceeds = round_money(price * quantity)
            new_qty = round_quantity(existing_qty - quantity)
            new_cash = round_money(cash_balance + proceeds)

            cur.execute(
                "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
                (new_cash, user_id),
            )

            if new_qty <= 0:
                cur.execute(
                    "DELETE FROM positions WHERE user_id = ? AND ticker = ?",
                    (user_id, ticker),
                )
                result_qty = 0.0
                result_avg_cost = 0.0
            else:
                cur.execute(
                    "UPDATE positions SET quantity = ?, updated_at = ? "
                    "WHERE user_id = ? AND ticker = ?",
                    (new_qty, now, user_id, ticker),
                )
                result_qty = new_qty
                result_avg_cost = existing_avg_cost

        cur.execute(
            "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), user_id, ticker, side, quantity, price, now),
        )

        # Immediate portfolio snapshot after the trade (PLAN.md §7).
        total_value = _compute_total_value(cur, price_cache, user_id, new_cash)
        cur.execute(
            "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
            "VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), user_id, round_money(total_value), now),
        )

        conn.commit()

        return {
            "ticker": ticker,
            "side": side,
            "quantity": quantity,
            "price": price,
            "cash_balance": new_cash,
            "position_quantity": result_qty,
            "position_avg_cost": result_avg_cost,
        }
    finally:
        conn.close()


def _compute_total_value(cur, price_cache: PriceCache, user_id: str, cash_balance: float) -> float:
    """Cash + market value of all open positions, using current cache prices."""
    cur.execute("SELECT ticker, quantity FROM positions WHERE user_id = ?", (user_id,))
    total = cash_balance
    for row in cur.fetchall():
        price = price_cache.get_price(row["ticker"])
        if price is not None:
            total += price * row["quantity"]
    return total


def record_snapshot(
    price_cache: PriceCache,
    db_path: Path | str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> None:
    """Record a portfolio_snapshots row for the current total value.

    Called periodically (every 30s) by a background task, per PLAN.md §6/§7.
    """
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT cash_balance FROM users_profile WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if row is None:
            return
        total_value = _compute_total_value(cur, price_cache, user_id, row["cash_balance"])
        cur.execute(
            "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
            "VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), user_id, round_money(total_value), _now()),
        )
        conn.commit()
    finally:
        conn.close()
