"""
PyraClaw Magnetic Stem — RuntimeMetrics
========================================
Thread-safe metrics collection for the Magnetic Stem runtime.
Supports counters (inc) and gauges (set) with atomic snapshot.

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import threading
from typing import Any, Dict


class RuntimeMetrics:
    """Thread-safe runtime metrics with counters and gauges."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: Dict[str, int] = {}
        self._gauges: Dict[str, Any] = {}

    # ── Counters ─────────────────────────────────────────────────────────
    def inc(self, key: str, amount: int = 1) -> None:
        """Increment a counter by *amount* (default 1)."""
        with self._lock:
            self._counters[key] = self._counters.get(key, 0) + amount

    # ── Gauges ───────────────────────────────────────────────────────────
    def set(self, key: str, value: Any) -> None:
        """Set a gauge to an arbitrary value."""
        with self._lock:
            self._gauges[key] = value

    # ── Snapshot ─────────────────────────────────────────────────────────
    def snapshot(self) -> Dict[str, Any]:
        """Return a point-in-time copy of all metrics."""
        with self._lock:
            merged: Dict[str, Any] = {}
            merged.update(self._counters)
            merged.update(self._gauges)
            return merged
