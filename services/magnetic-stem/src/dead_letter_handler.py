"""
PyraClaw Magnetic Stem — Dead-Letter Handler
==============================================
Records failed arrivals with full context so operators can inspect,
replay, or permanently discard them.

File naming: dead-{stage}-{timestamp_ns}.json

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class DeadLetterHandler:
    """Persist and list dead-lettered arrivals."""

    def __init__(self, dead_letter_dir: Optional[Path] = None) -> None:
        self._dir = dead_letter_dir or Path(
            os.environ.get("DEAD_LETTER_PATH", "/tmp/dead_letter")
        )
        self._dir.mkdir(parents=True, exist_ok=True)

    # ── Write ────────────────────────────────────────────────────────────
    def record_failure(
        self,
        source_path: str,
        payload: Dict[str, Any],
        error: str,
        stage: str,
    ) -> Path:
        """Atomically write a dead-letter record and return its path."""
        ts = time.time_ns()
        filename = f"dead-{stage}-{ts}.json"
        record = {
            "source_path": str(source_path),
            "payload": payload,
            "error": error,
            "stage": stage,
            "recorded_at": time.time(),
            "recorded_at_ns": ts,
        }
        out_path = self._dir / filename
        tmp_path = out_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
        tmp_path.rename(out_path)
        return out_path

    # ── Read ─────────────────────────────────────────────────────────────
    def list_dead_letters(self) -> List[Dict[str, Any]]:
        """Return every dead-letter record sorted newest-first."""
        records: List[Dict[str, Any]] = []
        for p in sorted(self._dir.glob("dead-*.json"), reverse=True):
            try:
                records.append(json.loads(p.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, OSError):
                continue
        return records
