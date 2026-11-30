"""
Read-only Alpaca client over plain REST (same approach as the engine's live_trader).

Only GET endpoints are used. The dashboard never places or cancels orders.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

import httpx


class BrokerNotConfigured(RuntimeError):
    pass


class BrokerError(RuntimeError):
    pass


class AlpacaReader:
    def __init__(self, key: str, secret: str, base_url: str,
                 transport: Optional[httpx.BaseTransport] = None, timeout: float = 10):
        self._client = httpx.Client(
            base_url=base_url,
            headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret},
            timeout=timeout,
            transport=transport,
        )

    def _get(self, path: str, params: Optional[dict] = None):
        try:
            r = self._client.get(path, params=params)
        except httpx.HTTPError as e:
            raise BrokerError(f"Alpaca request failed: {e.__class__.__name__}") from None
        if r.status_code in (401, 403):
            raise BrokerError("Alpaca rejected the credentials (check ALPACA_API_KEY/SECRET)")
        if r.status_code >= 400:
            raise BrokerError(f"Alpaca {path} returned {r.status_code}")
        return r.json()

    def account(self) -> dict:
        a = self._get("/v2/account")
        equity = float(a["equity"])
        last_equity = float(a.get("last_equity") or equity)
        return {
            "equity": equity,
            "cash": float(a["cash"]),
            "buying_power": float(a["buying_power"]),
            "last_equity": last_equity,
            "day_pnl": equity - last_equity,
            "status": a.get("status"),
        }

    def positions(self) -> List[dict]:
        out = []
        for p in self._get("/v2/positions"):
            qty = float(p["qty"])
            # Alpaca reports short qty as negative already; enforce it from `side`.
            if p.get("side") == "short" and qty > 0:
                qty = -qty
            out.append({
                "symbol": p["symbol"],
                "qty": qty,
                "avg_entry_price": float(p["avg_entry_price"]),
                "current_price": float(p["current_price"]),
                "market_value": float(p["market_value"]),
                "unrealized_pl": float(p["unrealized_pl"]),
            })
        return out

    def orders(self, limit: int = 100) -> List[dict]:
        rows = self._get("/v2/orders", {"status": "all", "limit": limit, "direction": "desc"})
        out = []
        for o in rows:
            out.append({
                "id": o.get("id"),
                "symbol": o.get("symbol"),
                "side": o.get("side"),
                "type": o.get("type") or o.get("order_type"),
                "time_in_force": o.get("time_in_force"),
                "qty": float(o["qty"]) if o.get("qty") else None,
                "filled_qty": float(o.get("filled_qty") or 0),
                "filled_avg_price": float(o["filled_avg_price"]) if o.get("filled_avg_price") else None,
                "status": o.get("status"),
                "submitted_at": o.get("submitted_at"),
                "filled_at": o.get("filled_at"),
            })
        return out

    def equity_history(self, period: str = "3M") -> List[dict]:
        h = self._get("/v2/account/portfolio/history",
                      {"period": period, "timeframe": "1D", "extended_hours": "false"})
        out = []
        for ts, eq in zip(h.get("timestamp") or [], h.get("equity") or []):
            if eq is None or eq <= 0:
                continue
            day = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
            out.append({"date": day, "equity": float(eq)})
        return out
