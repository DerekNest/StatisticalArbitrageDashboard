"""Runtime settings. Read from environment variables only; nothing is loaded from files."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

PAPER_URL = "https://paper-api.alpaca.markets"
LIVE_URL = "https://api.alpaca.markets"

# Assumes the two repos are cloned side by side.
DEFAULT_EXPORT_DIR = (Path(__file__).resolve().parents[3]
                      / "StatisticalArbitrageEngine" / "dashboard_export")


def _first(env: Mapping[str, str], *names: str) -> Optional[str]:
    for n in names:
        v = env.get(n)
        if v and v.strip():
            return v.strip()
    return None


def _bool(raw: Optional[str], default: bool) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    engine_export_dir: Path
    stale_after_hours: float
    alpaca_key: Optional[str]
    alpaca_secret: Optional[str]
    alpaca_paper: bool
    cors_origins: tuple

    @property
    def broker_configured(self) -> bool:
        return bool(self.alpaca_key and self.alpaca_secret)

    @property
    def alpaca_base_url(self) -> str:
        return PAPER_URL if self.alpaca_paper else LIVE_URL

    @classmethod
    def from_env(cls, env: Optional[Mapping[str, str]] = None) -> "Settings":
        env = os.environ if env is None else env
        origins = _first(env, "DASHBOARD_CORS_ORIGINS") or \
            "http://localhost:5173,http://127.0.0.1:5173"
        return cls(
            engine_export_dir=Path(_first(env, "ENGINE_EXPORT_DIR") or DEFAULT_EXPORT_DIR),
            stale_after_hours=float(_first(env, "ENGINE_STALE_HOURS") or 36),
            # Same names the engine's `statarb live` reads, then Alpaca's own SDK names.
            alpaca_key=_first(env, "ALPACA_API_KEY", "APCA_API_KEY_ID"),
            alpaca_secret=_first(env, "ALPACA_API_SECRET", "APCA_API_SECRET_KEY"),
            alpaca_paper=_bool(_first(env, "ALPACA_PAPER"), default=True),
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        )
