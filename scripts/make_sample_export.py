"""
Build sample_export/ with the real engine exporter on SYNTHETIC prices.

    python scripts/make_sample_export.py --engine ../StatisticalArbitrageEngine

The numbers are fake (seeded random walks), only the shapes are real. The
manifest is tagged "sample": true so the UI shows a banner.
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def synthetic_prices(tickers, n=420, seed=11):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n)
    out = {}
    for i in range(0, len(tickers), 2):
        y, x = tickers[i], tickers[i + 1]
        lx = np.log(40 + 60 * rng.random()) + np.cumsum(rng.normal(0, 0.012, n))
        eps = np.zeros(n)
        phi = 0.85 + 0.1 * rng.random()
        for t in range(1, n):
            eps[t] = phi * eps[t - 1] + rng.normal(0, 0.012)
        beta = 0.6 + 0.6 * rng.random()
        out[x] = np.exp(lx)
        out[y] = np.exp(0.5 + beta * lx + eps)
    return pd.DataFrame(out, index=idx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default=str(ROOT.parent / "StatisticalArbitrageEngine"))
    ap.add_argument("--out", default=str(ROOT / "sample_export"))
    args = ap.parse_args()

    sys.path.insert(0, args.engine)
    import export_dashboard as ex
    from config import CFG

    pairs = [("PSX", "VLO", "energy"), ("GS", "C", "financials"),
             ("EQR", "UDR", "realestate"), ("DUK", "WEC", "utilities"),
             ("TRV", "CB", "insurance"), ("HON", "EMR", "industrials")]
    tickers = [t for y, x, _ in pairs for t in (y, x)]
    prices = synthetic_prices(tickers)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pd.DataFrame([{"sector": s, "pair": f"{y}/{x}", "ticker_y": y, "ticker_x": x,
                       "score": round(0.85 - 0.04 * i, 4), "coint_pvalue": 0.01 + 0.008 * i,
                       "half_life": 7 + 2 * i, "hedge_ratio": 0.8, "hurst_exp": 0.2,
                       "correlation": 0.85, "spread_std": 0.02}
                      for i, (y, x, s) in enumerate(pairs)]).to_csv(
            tmp / "live_ranked_pairs.csv", index=False)
        last = prices.iloc[-15]
        state = {
            "positions": {
                "GS/C": {"pair": "GS/C", "direction": 1, "entry_date": str(prices.index[-15].date()),
                         "entry_price_y": float(last["GS"]), "entry_price_x": float(last["C"]),
                         "shares_y": 30.0, "shares_x": -45.0, "hedge_ratio": 0.92,
                         "entry_zscore": -2.31},
            },
            "last_rescreen": str(prices.index[-40].date()),
            "equity": 101250.0, "blacklisted": [],
            "trade_log": [
                {"pair": "PSX/VLO", "entry_date": str(prices.index[-90].date()),
                 "exit_date": str(prices.index[-78].date()), "net_pnl": 412.5, "forced": False},
                {"pair": "DUK/WEC", "entry_date": str(prices.index[-70].date()),
                 "exit_date": str(prices.index[-52].date()), "net_pnl": -238.1, "forced": True},
                {"pair": "EQR/UDR", "entry_date": str(prices.index[-50].date()),
                 "exit_date": str(prices.index[-41].date()), "net_pnl": 305.0, "forced": False},
            ],
        }
        (tmp / "live_state.json").write_text(json.dumps(state))
        logs = tmp / "live_logs"
        logs.mkdir()
        rng = np.random.default_rng(3)
        eq = 100000 * np.cumprod(1 + rng.normal(0.0003, 0.002, 60))
        for d, v in zip(prices.index[-60:], eq):
            (logs / f"{d.date()}.json").write_text(json.dumps({"date": str(d.date()), "equity": float(v), "n_open": 1}))
        res = tmp / "results"
        res.mkdir()
        folds = pd.DataFrame([
            {"fold": i + 1, "train_start": f"{2018 + i}-01-02", "train_end": f"{2019 + i}-12-31",
             "test_start": f"{2020 + i}-01-02", "test_end": f"{2020 + i}-12-31",
             "n_pairs": 10 + 3 * i, "n_trades": [6, 14, 9, 4][i],
             "total_return_pct": [1.1, -0.6, 2.0, 0.4][i], "ann_return_pct": [1.1, -0.6, 2.0, 0.4][i],
             "ann_vol_pct": 3.0, "sharpe": [0.42, -0.18, 0.71, 0.15][i], "sortino": 0.5,
             "calmar": 0.4, "max_dd_pct": [-1.8, -2.9, -1.4, -1.1][i], "win_days_pct": 51.0}
            for i in range(4)])
        folds.to_csv(res / "wf_fold_summary.csv", index=False)
        wf_idx = pd.bdate_range("2020-01-02", "2023-12-29")
        wf = pd.Series(100000 * np.cumprod(1 + rng.normal(0.00015, 0.002, len(wf_idx))), index=wf_idx)
        wf.to_csv(res / "wf_equity_curve.csv")

        out = Path(args.out)
        if out.exists():
            shutil.rmtree(out)
        manifest = ex.export(prices, out, engine_dir=tmp, history_bars=252, cfg=CFG)

    manifest["sample"] = True
    manifest["engine_commit"] = None
    manifest["ranked_pairs_source"] = "synthetic"
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    # Source paths point at a deleted temp dir; label them instead.
    bt = json.loads((out / "backtest.json").read_text())
    if bt.get("walk_forward"):
        bt["walk_forward"]["source"]["file"] = "synthetic"
    (out / "backtest.json").write_text(json.dumps(bt, indent=1))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
