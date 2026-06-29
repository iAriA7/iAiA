"""
PyraClaw Magnetic Stem — Audit Logger
=======================================
Append-only JSONL audit log with SHA-256 hash chain.
Every entry stores the hash of the previous entry so tampering
is detectable by ``AuditLogger.verify_chain(path)``.

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


_GENESIS_HASH = "0" * 64  # genesis block prev_hash


class AuditLogger:
    """Append-only JSONL logger with hash-chain integrity."""

    def __init__(self, log_path: Optional[Path] = None) -> None:
        self._path = Path(log_path) if log_path else Path(
            os.environ.get("AUDIT_LOG_PATH", "/tmp/audit.jsonl")
        )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._prev_hash: str = self._recover_prev_hash()

    # ── Internal ─────────────────────────────────────────────────────────
    def _recover_prev_hash(self) -> str:
        """Read the last line of an existing log to continue the chain."""
        if self._path.exists():
            lines = self._path.read_text(encoding="utf-8").strip().splitlines()
            if lines:
                try:
                    last = json.loads(lines[-1])
                    return last.get("hash", _GENESIS_HASH)
                except json.JSONDecodeError:
                    pass
        return _GENESIS_HASH

    @staticmethod
    def _compute_hash(entry: Dict[str, Any]) -> str:
        """SHA-256 of the canonical JSON (sorted keys, no hash field)."""
        canonical = {k: v for k, v in entry.items() if k != "hash"}
        raw = json.dumps(canonical, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    # ── Public API ───────────────────────────────────────────────────────
    def log(
        self,
        event: str,
        *,
        stage: str = "",
        result: str = "",
        agent_id: Optional[int] = None,
        **extra: Any,
    ) -> Dict[str, Any]:
        """Append a single audit entry and return it."""
        with self._lock:
            entry: Dict[str, Any] = {
                "event": event,
                "stage": stage,
                "result": result,
                "ts": time.time(),
                "prev_hash": self._prev_hash,
            }
            if agent_id is not None:
                entry["agent_id"] = agent_id
            entry.update(extra)
            entry["hash"] = self._compute_hash(entry)
            self._prev_hash = entry["hash"]

            with open(self._path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, default=str) + "\n")
            return entry

    def log_transition(
        self,
        agent_id: int,
        from_state: str,
        to_state: str,
        reason: str,
        seal: str,
    ) -> Dict[str, Any]:
        """Log an agent state transition with capsule seal."""
        return self.log(
            "state_transition",
            stage="transition",
            result=to_state,
            agent_id=agent_id,
            from_state=from_state,
            to_state=to_state,
            reason=reason,
            capsule_seal=seal,
        )

    # ── Verification ─────────────────────────────────────────────────────
    @staticmethod
    def verify_chain(log_path: Path) -> Tuple[bool, Optional[int]]:
        """
        Walk the log and verify every hash link.

        Returns
        -------
        (True, None)          if the chain is intact.
        (False, broken_line)  1-indexed line where the chain breaks.
        """
        path = Path(log_path)
        if not path.exists():
            return True, None

        lines = path.read_text(encoding="utf-8").strip().splitlines()
        prev = _GENESIS_HASH

        for idx, raw in enumerate(lines):
            entry = json.loads(raw)
            # Check prev_hash link
            if entry.get("prev_hash") != prev:
                return False, idx + 1  # 1-indexed

            # Recompute hash
            expected = AuditLogger._compute_hash(entry)
            actual = entry.get("hash", "")
            if actual != expected:
                return False, idx + 1  # 1-indexed

            prev = actual

        return True, None
