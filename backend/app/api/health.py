"""Health check: GET /api/health.

Checks the process is alive, the DB is reachable, and the market data
background task is running.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Request

from app.db import get_connection
from app.deps import get_db_path

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health(
    request: Request,
    db_path: Path | str | None = Depends(get_db_path),
) -> dict:
    db_ok = True
    try:
        conn = get_connection(db_path)
        try:
            conn.execute("SELECT 1")
        finally:
            conn.close()
    except Exception:
        db_ok = False

    market_source = getattr(request.app.state, "market_source", None)
    market_task = getattr(request.app.state, "market_task", None)
    market_running = (
        market_source is not None
        and market_task is not None
        and not market_task.done()
    )

    status = "ok" if (db_ok and market_running) else "degraded"

    return {
        "status": status,
        "db_ok": db_ok,
        "market_data_running": market_running,
    }
