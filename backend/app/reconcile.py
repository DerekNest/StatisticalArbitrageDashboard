"""Compare the engine's position book against what the broker actually holds."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

# live_trader submits int(abs(qty)) shares but records the unrounded share
# count, so up to one share of drift per pair leg is expected, not an error.
TOLERANCE_PER_LEG = 1.0


def reconcile(engine_positions: List[dict], broker_positions: List[dict]) -> List[dict]:
    expected: Dict[str, float] = defaultdict(float)
    legs: Dict[str, int] = defaultdict(int)
    pairs_by_symbol: Dict[str, List[str]] = defaultdict(list)
    for p in engine_positions:
        for sym, qty in ((p["ticker_y"], p.get("shares_y") or 0),
                         (p["ticker_x"], p.get("shares_x") or 0)):
            expected[sym] += float(qty)
            legs[sym] += 1
            pairs_by_symbol[sym].append(p["pair"])

    actual = {b["symbol"]: float(b["qty"]) for b in broker_positions}

    rows = []
    for sym in sorted(set(expected) | set(actual)):
        exp = expected.get(sym)
        act = actual.get(sym)
        if exp is None:
            status = "untracked_at_broker"
        elif act is None:
            status = "missing_at_broker"
        elif abs(exp - act) <= TOLERANCE_PER_LEG * legs[sym]:
            status = "match"
        else:
            status = "mismatch"
        rows.append({
            "symbol": sym,
            "pairs": pairs_by_symbol.get(sym, []),
            "engine_qty": exp,
            "broker_qty": act,
            "diff": None if exp is None or act is None else act - exp,
            "status": status,
        })
    return rows
