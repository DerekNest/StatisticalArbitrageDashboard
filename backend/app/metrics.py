"""
Performance summaries for the live track record.

These are descriptive statistics of realised results (equity points and closed
trades). They are not strategy math: pairs, hedge ratios and z-scores come only
from the engine export.
"""

from __future__ import annotations

import math
from typing import List, Optional

TRADING_DAYS = 252


def equity_stats(curve: List[dict]) -> Optional[dict]:
    """Sharpe (rf = 0, daily, annualised), max drawdown and total return."""
    values = [float(p["equity"]) for p in curve if p.get("equity")]
    if len(values) < 2:
        return None
    rets = [b / a - 1 for a, b in zip(values, values[1:]) if a > 0]
    n = len(rets)
    mean = sum(rets) / n
    var = sum((r - mean) ** 2 for r in rets) / (n - 1) if n > 1 else 0.0
    std = math.sqrt(var)
    peak, max_dd = values[0], 0.0
    for v in values:
        peak = max(peak, v)
        max_dd = min(max_dd, v / peak - 1)
    return {
        "n_days": len(values),
        "total_return_pct": (values[-1] / values[0] - 1) * 100,
        "sharpe": (mean / std) * math.sqrt(TRADING_DAYS) if std > 0 else None,
        "ann_vol_pct": std * math.sqrt(TRADING_DAYS) * 100,
        "max_drawdown_pct": max_dd * 100,
    }


def trade_stats(trades: List[dict]) -> Optional[dict]:
    """Win rate and profit factor over closed round-trip trades (not days)."""
    pnls = [float(t["net_pnl"]) for t in trades if t.get("net_pnl") is not None]
    if not pnls:
        return None
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    gross_loss = -sum(losses)
    return {
        "n_trades": len(pnls),
        "win_rate_pct": len(wins) / len(pnls) * 100,
        "net_pnl": sum(pnls),
        "avg_win": sum(wins) / len(wins) if wins else None,
        "avg_loss": sum(losses) / len(losses) if losses else None,
        "profit_factor": sum(wins) / gross_loss if gross_loss > 0 else None,
        "n_forced": sum(1 for t in trades if t.get("forced")),
    }
