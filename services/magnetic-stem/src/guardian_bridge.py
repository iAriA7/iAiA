"""
PyraClaw Magnetic Stem — Guardian Bridge
==========================================
Bridge to the iAiA Guardian supervisor.  When the guardian module
is not installed the bridge falls back to **passthrough mode**
(returns ``None`` → allow all arrivals).

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Optional

# ── Attempt to import the real guardian ──────────────────────────────────────
_GUARDIAN_AVAILABLE: bool = False
try:
    import iaia_guardian  # type: ignore[import-untyped]
    _GUARDIAN_AVAILABLE = True
except (ImportError, TypeError):
    _GUARDIAN_AVAILABLE = False


class GuardianBridge:
    """
    Thin bridge to the iAiA Guardian.

    Class-level ``_supervisor`` holds the guardian instance (or ``None``).
    If the guardian is unavailable, ``evaluate_arrival`` returns ``None``
    which the runtime interprets as "allow".
    """

    _supervisor: Any = None

    # ── Evaluate ─────────────────────────────────────────────────────────
    @classmethod
    def evaluate_arrival(
        cls, arrival: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Ask the guardian whether *arrival* should be allowed.

        Returns
        -------
        ``None``
            Passthrough — no guardian available or no objection.
        dict
            A verdict dict with keys: allowed, verdict, risk_score,
            blocking_agent, reason, task_hash.
        """
        if not _GUARDIAN_AVAILABLE or cls._supervisor is None:
            return None

        # Real guardian path (production)
        try:
            verdict = cls._supervisor.evaluate(arrival)
            return verdict
        except Exception:
            # Guardian error → passthrough to avoid blocking the pipeline
            return None

    # ── Helpers ──────────────────────────────────────────────────────────
    @classmethod
    def is_available(cls) -> bool:
        return _GUARDIAN_AVAILABLE and cls._supervisor is not None

    @classmethod
    def set_supervisor(cls, supervisor: Any) -> None:
        cls._supervisor = supervisor
