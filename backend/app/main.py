"""
StatArb Dashboard API.

Strategy data (pairs, z-scores, the engine's book, backtests) comes from the
engine's export folder. Broker data (account, fills, actual holdings) comes
from Alpaca, read-only, and only if credentials are set in the environment.

Run:  uvicorn app.main:app --reload --port 8000   (from backend/)
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .broker import AlpacaReader, BrokerError, BrokerNotConfigured
from .engine_store import EngineDataError, EngineStore
from .metrics import equity_stats, trade_stats
from .reconcile import reconcile
from .settings import Settings


def create_app(settings: Optional[Settings] = None,
               broker: Optional[AlpacaReader] = None) -> FastAPI:
    settings = settings or Settings.from_env()
    store = EngineStore(settings.engine_export_dir, settings.stale_after_hours)
    if broker is None and settings.broker_configured:
        broker = AlpacaReader(settings.alpaca_key, settings.alpaca_secret,
                              settings.alpaca_base_url)

    app = FastAPI(title="StatArb Dashboard API", version="2.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    def engine(name: str):
        try:
            return store.get(name)
        except EngineDataError as e:
            raise HTTPException(status_code=503, detail=str(e))

    def need_broker() -> AlpacaReader:
        if broker is None:
            raise HTTPException(
                status_code=503,
                detail="Broker not configured: set ALPACA_API_KEY and ALPACA_API_SECRET.",
            )
        return broker

    def call_broker(fn, *args):
        try:
            return fn(*args)
        except (BrokerError, BrokerNotConfigured) as e:
            raise HTTPException(status_code=502, detail=str(e))

    # ---------------- status ----------------

    @app.get("/api/health")
    def health():
        return {
            "time": datetime.now(timezone.utc).isoformat(),
            "engine": store.freshness(),
            "broker": {"configured": broker is not None, "paper": settings.alpaca_paper},
        }

    @app.get("/api/engine/manifest")
    def manifest():
        try:
            return store.manifest()
        except EngineDataError as e:
            raise HTTPException(status_code=503, detail=str(e))

    # ---------------- strategy (engine) ----------------

    @app.get("/api/pairs")
    def pairs():
        return {"pairs": engine("pairs"), "signal": store.manifest()["signal"]}

    @app.get("/api/zscores")
    def zscores(pair: str = Query(..., description="e.g. PSX/VLO")):
        series = engine("zscores")
        if pair not in series:
            raise HTTPException(status_code=404, detail=f"No z-score series for {pair}")
        return {"pair": pair, "signal": store.manifest()["signal"], "series": series[pair]}

    @app.get("/api/positions")
    def positions():
        book = engine("positions")
        held = None
        recon = None
        broker_error = None
        if broker is not None:
            try:
                held = broker.positions()
                recon = reconcile(book, held)
            except BrokerError as e:
                broker_error = str(e)
        return {
            "engine": book,
            "engine_mtm_total": sum(p["mtm_pnl"] or 0 for p in book),
            "broker": held,
            "broker_error": broker_error,
            "reconciliation": recon,
        }

    @app.get("/api/backtest")
    def backtest():
        return engine("backtest")

    @app.get("/api/live")
    def live():
        data = engine("live")
        return {
            **data,
            "equity_stats": equity_stats(data.get("equity", [])),
            "trade_stats": trade_stats(data.get("trades", [])),
        }

    # ---------------- broker (Alpaca, read-only) ----------------

    @app.get("/api/broker/account")
    def account():
        b = need_broker()
        acct = call_broker(b.account)
        capital = None
        try:
            capital = store.manifest()["risk"]["capital"]
        except (EngineDataError, KeyError):
            pass
        acct["initial_capital"] = capital
        acct["total_pnl"] = acct["equity"] - capital if capital else None
        acct["paper"] = settings.alpaca_paper
        return acct

    @app.get("/api/broker/equity")
    def broker_equity(period: str = Query("3M", pattern="^(1W|1M|3M|6M|1A|all)$")):
        b = need_broker()
        curve = call_broker(b.equity_history, period)
        return {"period": period, "curve": curve, "stats": equity_stats(curve)}

    @app.get("/api/broker/orders")
    def orders(limit: int = Query(100, ge=1, le=500)):
        b = need_broker()
        return {"orders": call_broker(b.orders, limit)}

    return app


app = create_app()
