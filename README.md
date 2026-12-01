# StatArb Dashboard

Monitoring dashboard for the [Statistical Arbitrage Engine](https://github.com/DerekNest/StatisticalArbitrageEngine).
It shows what the **engine** sees (its pairs, hedge ratios, z-scores, signals, position book and backtests) next to what the
**broker** holds (Alpaca account, holdings, orders), and flags any difference between the two.

**Stack:** FastAPI · React 18 · Recharts · Vite

![Dashboard preview (synthetic sample data)](image.png)

## How it fits together

```
StatisticalArbitrageEngine                         StatisticalArbitrageDashboard
──────────────────────────                         ─────────────────────────────
statarb live   ─┐                                  backend/ (FastAPI, read-only)
walk-forward   ├─► statarb export ─────► dashboard_export/*.json ─► /api/pairs, /api/zscores,
backtest       ─┘   (engine's own math)                                /api/positions, /api/backtest, /api/live
                                                    Alpaca REST (GET only) ─► /api/broker/*
                                                                 │
                                                    frontend/ (React) ◄──────┘
```

The dashboard does **no strategy math**. Pairs, hedge ratios and z-scores are produced by the engine's own
live pair models (`statarb.live.trader.build_live_models`: screener β fixed at each rescreen, seeded z-score, the
rescreen's tuned thresholds) inside `statarb export`, so the chart always matches what the live trader acted on. The only numbers the API computes itself are descriptive stats of realised results
(Sharpe and drawdown of the equity curve, win rate and profit factor of closed trades).

## Panels

| Panel | Source | What it shows |
|---|---|---|
| Header | health + Alpaca | Engine export freshness (stale after 36 h), broker mode, equity, day and total P&L |
| Active Pairs | `pairs.json` | Every ranked pair: smoothed z, today's signal (enter / hold / exit / stop / flat), regime, traded hedge ratio, half-life, cointegration p-value |
| Z-Score | `zscores.json` | Raw and smoothed z for the selected pair with the engine's own entry / exit / stop bands; shading where the model holds a position |
| Positions | `positions.json` + Alpaca | The engine's book marked to last close, and a per-symbol check against real broker holdings |
| Live Track Record | `live.json` | Daily equity from `live_logs/`, closed trades, per-trade win rate and profit factor |
| Backtest | `backtest.json` | Walk-forward folds (out-of-sample) and the in-sample run, kept on separate tabs |
| Broker Orders | Alpaca | Recent orders with fills |

## Setup

### 1. Engine: write the export

In the engine repo, after `statarb live` runs (same scheduled task):

```bash
statarb export                        # writes dashboard_export/
```

### 2. Backend

Configuration comes **only from environment variables**; no `.env` file is read. See `.env.example` for the full list.

```bash
cd backend
pip install -r requirements.txt

# Defaults to ../StatisticalArbitrageEngine/dashboard_export when the repos sit side by side
export ENGINE_EXPORT_DIR=/path/to/StatisticalArbitrageEngine/dashboard_export
# Optional, read-only broker view (same names as the engine's `statarb live`):
export ALPACA_API_KEY=...        # PowerShell: $env:ALPACA_API_KEY = "..."
export ALPACA_API_SECRET=...
export ALPACA_PAPER=true         # default

uvicorn app.main:app --port 8000
```

Without Alpaca variables the dashboard still runs; broker panels say "not connected".
Without an engine export, the engine panels explain how to create one.

To try it with no engine at all: `export ENGINE_EXPORT_DIR=../sample_export` (synthetic data, shown with a banner).

### 3. Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, proxies /api to :8000
```

## Export contract (schema v1)

`statarb export` writes these files. `manifest.json` is written last; the API refuses any other `schema_version`.

| File | Contents |
|---|---|
| `manifest.json` | `schema_version`, `generated_at`, `engine_commit`, `prices_through`, signal config (`entry_z`, `exit_z`, `stop_z`, `zscore_window`, `hedge_method`), risk config (`capital`, `max_pairs`) |
| `pairs.json` | List of pairs: screening stats plus `latest` {date, zscore, zscore_smoothed, hedge_ratio, regime, model_position, action} |
| `zscores.json` | `{pair: [{date, spread, zscore, zscore_smoothed, hedge_ratio, regime, position}]}` |
| `positions.json` | Engine book from `live_state.json` with last prices and mark-to-market P&L |
| `live.json` | `trades` (closed), `equity` (from `live_logs/`), `blacklisted`, `last_rescreen` |
| `backtest.json` | `walk_forward` {folds, aggregate, equity_curve} and `in_sample` {metrics, equity_curve, trades}; either may be null |

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest -q
```

CI runs the backend tests and the frontend build on every pull request.

## Security notes

- The API only issues `GET` requests to Alpaca. It cannot place or cancel orders.
- Credentials are read from the process environment. `.env` files are git-ignored and are not loaded.
- An earlier commit of this repo (`75d729b`) contained Alpaca paper keys. Those keys must be treated as public and rotated.

---

Built by [Derek Nest](https://linkedin.com/in/dereknest) · [GitHub](https://github.com/DerekNest)
