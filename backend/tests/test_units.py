import math

from app.metrics import equity_stats, trade_stats
from app.reconcile import reconcile
from app.settings import Settings


def test_settings_env_only_and_fallback_names():
    s = Settings.from_env({"APCA_API_KEY_ID": "a", "APCA_API_SECRET_KEY": "b"})
    assert s.broker_configured and s.alpaca_paper
    assert s.alpaca_base_url.startswith("https://paper-api")
    s = Settings.from_env({"ALPACA_API_KEY": "x", "APCA_API_KEY_ID": "y",
                           "ALPACA_API_SECRET": "z", "ALPACA_PAPER": "false"})
    assert s.alpaca_key == "x" and not s.alpaca_paper
    assert not Settings.from_env({"ALPACA_API_KEY": "  "}).broker_configured


def test_equity_stats_known_values():
    curve = [{"equity": v} for v in (100, 110, 99, 108.9)]
    s = equity_stats(curve)
    assert math.isclose(s["total_return_pct"], 8.9)
    assert math.isclose(s["max_drawdown_pct"], -10.0)
    assert equity_stats([{"equity": 1}]) is None


def test_equity_stats_flat_curve_has_no_sharpe():
    assert equity_stats([{"equity": 5}] * 3)["sharpe"] is None


def test_trade_stats():
    s = trade_stats([{"net_pnl": 10}, {"net_pnl": -5, "forced": True}, {"net_pnl": 20}])
    assert s["n_trades"] == 3 and s["n_forced"] == 1
    assert math.isclose(s["profit_factor"], 6.0)
    assert trade_stats([]) is None
    assert trade_stats([{"net_pnl": 3}])["profit_factor"] is None


def test_reconcile_symbol_in_two_pairs_and_mismatch():
    book = [
        {"pair": "A/B", "ticker_y": "A", "ticker_x": "B", "shares_y": 10, "shares_x": -8},
        {"pair": "C/B", "ticker_y": "C", "ticker_x": "B", "shares_y": -5, "shares_x": 4},
    ]
    broker = [{"symbol": "A", "qty": 10}, {"symbol": "B", "qty": 0}]
    rows = {r["symbol"]: r for r in reconcile(book, broker)}
    assert rows["A"]["status"] == "match"
    assert rows["B"]["engine_qty"] == -4 and rows["B"]["status"] == "mismatch"
    assert rows["B"]["pairs"] == ["A/B", "C/B"]
    assert rows["C"]["status"] == "missing_at_broker"
