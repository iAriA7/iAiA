"""
PyraClaw Magnetic Stem — Vault Client
=======================================
HMAC-SHA256 signing for capsule seals, nonce replay rejection,
and attestation writes to the sovereign vault.

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional, Set


# Maximum age (seconds) for an incoming nonce timestamp
_NONCE_MAX_AGE = 300  # 5 minutes


class VaultClient:
    """HMAC-authenticated vault client with nonce replay protection."""

    # ── Class-level nonce cache (shared across instances) ────────────────
    _nonce_cache: Set[str] = set()
    _nonce_cache_lock: threading.Lock = threading.Lock()

    def __init__(
        self,
        vault_url: str = "",
        vault_token: str = "",
        hmac_secret: str = "",
    ) -> None:
        self._vault_url = vault_url or os.environ.get("VAULT_URL", "")
        self._vault_token = vault_token or os.environ.get("VAULT_TOKEN", "")
        self._hmac_secret = (
            hmac_secret or os.environ.get("IAIA_HMAC_SECRET", "")
        ).encode("utf-8")

    # ── Factory ──────────────────────────────────────────────────────────
    @classmethod
    def from_env(cls) -> "VaultClient":
        """Create a VaultClient from environment variables."""
        return cls(
            vault_url=os.environ.get("VAULT_URL", ""),
            vault_token=os.environ.get("VAULT_TOKEN", ""),
            hmac_secret=os.environ.get("IAIA_HMAC_SECRET", ""),
        )

    # ── HMAC Signing ─────────────────────────────────────────────────────
    def _sign(self, body: bytes) -> str:
        """Return the HMAC-SHA256 hex digest of *body*."""
        if not self._hmac_secret:
            return "unsigned"
        return hmac.new(self._hmac_secret, body, hashlib.sha256).hexdigest()

    # ── Nonce Replay Protection ──────────────────────────────────────────
    @classmethod
    def verify_incoming_nonce(cls, nonce: str, ts: int) -> bool:
        """
        Accept a (nonce, timestamp) pair exactly once.

        Returns ``False`` if:
          * The timestamp is stale (> 300 s old).
          * The nonce has already been seen.
        """
        now = int(time.time())
        if abs(now - ts) > _NONCE_MAX_AGE:
            return False

        with cls._nonce_cache_lock:
            if nonce in cls._nonce_cache:
                return False
            cls._nonce_cache.add(nonce)
            return True

    # ── Attestation ──────────────────────────────────────────────────────
    def write_attestation(
        self,
        agent_id: int,
        sovereign_name: str,
        capsule_seal: str,
        capsule_doi: str,
        **extra: Any,
    ) -> Dict[str, Any]:
        """
        Write an attestation record to the vault.

        In production this would POST to the vault API; here we build
        the signed payload and return it for the caller to persist.
        """
        payload = {
            "agent_id": agent_id,
            "sovereign_name": sovereign_name,
            "capsule_seal": capsule_seal,
            "capsule_doi": capsule_doi,
            "ts": time.time(),
        }
        payload.update(extra)
        body = json.dumps(payload, sort_keys=True).encode("utf-8")
        payload["hmac_signature"] = self._sign(body)
        return payload
