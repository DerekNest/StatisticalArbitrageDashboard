"""
Read the folder written by the engine's export_dashboard.py.

The dashboard treats these files as the single source of truth for pairs,
hedge ratios, z-scores, the engine's own position book and backtest results.
It never recomputes any of them.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Optional, Tuple

SUPPORTED_SCHEMA = 1
FILES = ("manifest", "pairs", "zscores", "positions", "live", "backtest")


class EngineDataError(RuntimeError):
    """The export folder is missing, unreadable or a schema we don't know."""


class EngineStore:
    def __init__(self, export_dir: Path, stale_after_hours: float = 36):
        self.export_dir = Path(export_dir)
        self.stale_after_hours = stale_after_hours
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self._lock = Lock()

    def _load(self, name: str) -> Any:
        path = self.export_dir / f"{name}.json"
        try:
            mtime = path.stat().st_mtime
        except FileNotFoundError:
            raise EngineDataError(
                f"{path} not found. Run `python export_dashboard.py` in the engine "
                f"repo, or point ENGINE_EXPORT_DIR at its output folder."
            ) from None
        with self._lock:
            hit = self._cache.get(name)
            if hit and hit[0] == mtime:
                return hit[1]
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise EngineDataError(f"{path} is not valid JSON: {e}") from None
        with self._lock:
            self._cache[name] = (mtime, data)
        return data

    def manifest(self) -> dict:
        m = self._load("manifest")
        version = m.get("schema_version")
        if version != SUPPORTED_SCHEMA:
            raise EngineDataError(
                f"Engine export schema_version={version!r}; this dashboard reads "
                f"version {SUPPORTED_SCHEMA}. Update one side to match."
            )
        return m

    def get(self, name: str) -> Any:
        if name not in FILES:
            raise KeyError(name)
        self.manifest()  # schema gate on every read
        return self._load(name)

    def freshness(self, now: Optional[datetime] = None) -> dict:
        """Status block for /api/health. Never raises."""
        try:
            m = self.manifest()
        except EngineDataError as e:
            return {"available": False, "error": str(e)}
        now = now or datetime.now(timezone.utc)
        generated = datetime.fromisoformat(m["generated_at"])
        if generated.tzinfo is None:
            generated = generated.replace(tzinfo=timezone.utc)
        age_h = (now - generated).total_seconds() / 3600
        return {
            "available": True,
            "generated_at": m["generated_at"],
            "prices_through": m.get("prices_through"),
            "engine_commit": m.get("engine_commit"),
            "age_hours": round(age_h, 2),
            "stale": age_h > self.stale_after_hours,
            "sample": bool(m.get("sample", False)),
        }
