import json
import shutil
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.broker import AlpacaReader  # noqa: E402
from app.main import create_app  # noqa: E402
from app.settings import Settings  # noqa: E402

SAMPLE = Path(__file__).resolve().parents[2] / "sample_export"


@pytest.fixture
def export_dir(tmp_path):
    d = tmp_path / "export"
    shutil.copytree(SAMPLE, d)
    return d


def make_settings(export_dir, **env):
    return Settings.from_env({"ENGINE_EXPORT_DIR": str(export_dir), **env})


ALPACA_POSITIONS = [
    {"symbol": "GS", "qty": "30", "side": "long", "avg_entry_price": "400",
     "current_price": "410", "market_value": "12300", "unrealized_pl": "300"},
    {"symbol": "C", "qty": "-44", "side": "short", "avg_entry_price": "60",
     "current_price": "61", "market_value": "-2684", "unrealized_pl": "-44"},
    {"symbol": "XOM", "qty": "5", "side": "long", "avg_entry_price": "100",
     "current_price": "101", "market_value": "505", "unrealized_pl": "5"},
]


def alpaca_handler(request: httpx.Request) -> httpx.Response:
    assert request.method == "GET", "dashboard must never write to the broker"
    assert request.headers["APCA-API-KEY-ID"] == "k"
    p = request.url.path
    if p == "/v2/account":
        return httpx.Response(200, json={"equity": "101000", "last_equity": "100800",
                                         "cash": "50000", "buying_power": "150000",
                                         "status": "ACTIVE"})
    if p == "/v2/positions":
        return httpx.Response(200, json=ALPACA_POSITIONS)
    if p == "/v2/orders":
        return httpx.Response(200, json=[{"id": "1", "symbol": "GS", "side": "buy",
                                          "type": "market", "time_in_force": "cls",
                                          "qty": "30", "filled_qty": "30",
                                          "filled_avg_price": "400", "status": "filled",
                                          "submitted_at": "2025-01-01T20:50:00Z",
                                          "filled_at": "2025-01-01T21:00:00Z"}])
    if p == "/v2/account/portfolio/history":
        return httpx.Response(200, json={"timestamp": [1735689600, 1735776000, 1735862400],
                                         "equity": [100000, 0, 100500]})
    return httpx.Response(404)


@pytest.fixture
def client(export_dir):
    return TestClient(create_app(make_settings(export_dir)))


@pytest.fixture
def broker_client(export_dir):
    reader = AlpacaReader("k", "s", "https://paper-api.alpaca.markets",
                          transport=httpx.MockTransport(alpaca_handler))
    settings = make_settings(export_dir, ALPACA_API_KEY="k", ALPACA_API_SECRET="s")
    return TestClient(create_app(settings, broker=reader))
