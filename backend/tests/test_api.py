import json

from conftest import make_settings
from fastapi.testclient import TestClient

from app.main import create_app


def test_health_reports_engine_and_no_broker(client):
    h = client.get("/api/health").json()
    assert h["engine"]["available"] is True
    assert h["engine"]["sample"] is True
    assert h["broker"] == {"configured": False, "paper": True}


def test_pairs_come_from_export_verbatim(client, export_dir):
    body = client.get("/api/pairs").json()
    on_disk = json.loads((export_dir / "pairs.json").read_text())
    assert body["pairs"] == on_disk
    manifest = json.loads((export_dir / "manifest.json").read_text())
    assert body["signal"] == manifest["signal"]


def test_zscores_by_pair(client, export_dir):
    on_disk = json.loads((export_dir / "zscores.json").read_text())
    pair = next(iter(on_disk))
    r = client.get("/api/zscores", params={"pair": pair})
    assert r.status_code == 200
    assert r.json()["series"] == on_disk[pair]
    assert client.get("/api/zscores", params={"pair": "NOPE/NOPE"}).status_code == 404


def test_missing_export_is_503_not_crash(tmp_path):
    c = TestClient(create_app(make_settings(tmp_path / "nothing")))
    r = c.get("/api/pairs")
    assert r.status_code == 503
    assert "export_dashboard.py" in r.json()["detail"]
    assert c.get("/api/health").json()["engine"]["available"] is False


def test_schema_version_mismatch_is_rejected(client, export_dir):
    m = json.loads((export_dir / "manifest.json").read_text())
    m["schema_version"] = 99
    (export_dir / "manifest.json").write_text(json.dumps(m))
    r = client.get("/api/pairs")
    assert r.status_code == 503
    assert "schema_version" in r.json()["detail"]


def test_store_picks_up_new_export(client, export_dir):
    import os
    pairs = json.loads((export_dir / "pairs.json").read_text())
    pairs = pairs[:1]
    path = export_dir / "pairs.json"
    path.write_text(json.dumps(pairs))
    st = path.stat()
    os.utime(path, (st.st_atime, st.st_mtime + 5))
    assert len(client.get("/api/pairs").json()["pairs"]) == 1


def test_broker_endpoints_503_without_credentials(client):
    for path in ("/api/broker/account", "/api/broker/orders", "/api/broker/equity"):
        r = client.get(path)
        assert r.status_code == 503
        assert "ALPACA_API_KEY" in r.json()["detail"]


def test_positions_without_broker(client):
    body = client.get("/api/positions").json()
    assert body["engine"][0]["pair"] == "GS/C"
    assert body["broker"] is None and body["reconciliation"] is None


def test_positions_reconcile_with_broker(broker_client):
    body = broker_client.get("/api/positions").json()
    status = {r["symbol"]: r["status"] for r in body["reconciliation"]}
    # engine book: GS +30, C -45; broker: GS +30, C -44 (int rounding), XOM +5
    assert status == {"GS": "match", "C": "match", "XOM": "untracked_at_broker"}


def test_broker_account_uses_engine_capital(broker_client):
    a = broker_client.get("/api/broker/account").json()
    assert a["equity"] == 101000
    assert a["initial_capital"] == 100000
    assert a["total_pnl"] == 1000
    assert a["day_pnl"] == 200
    assert a["paper"] is True


def test_broker_equity_drops_zero_points(broker_client):
    body = broker_client.get("/api/broker/equity").json()
    assert [p["equity"] for p in body["curve"]] == [100000, 100500]
    assert broker_client.get("/api/broker/equity", params={"period": "x"}).status_code == 422


def test_live_has_trade_stats(client):
    body = client.get("/api/live").json()
    ts = body["trade_stats"]
    assert ts["n_trades"] == 3
    assert round(ts["win_rate_pct"], 2) == 66.67
    assert body["equity_stats"]["n_days"] == 60
