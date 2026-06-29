"""
PyraClaw Magnetic Stem — Wash Runtime
=======================================
Processes raw arrivals through the sovereign wash pipeline:
  1. Compute hardening score (threat level, provider trust, region)
  2. Generate HMAC-SHA256 capsule seal
  3. Assign sovereign name, tier, role, style code
  4. Write washed artifact or quarantine

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional


# ── Constants ────────────────────────────────────────────────────────────────
DOI = "10.5281/zenodo.18910246"
PATENT = "PCT/EP2025/080977"

# Sovereign name pool (deterministic from assigned_id)
_NAME_POOL = [
    "Cleo", "Orion", "Vega", "Lyra", "Atlas",
    "Nova", "Pyra", "Nemo", "Astra", "Zenith",
]

# Threat-level penalty map
_THREAT_PENALTY: Dict[str, float] = {
    "NONE": 0.00,
    "LOW": 0.05,
    "MEDIUM": 0.20,
    "HIGH": 0.40,
    "CRITICAL": 0.60,
}

# Provider trust bonus
_PROVIDER_BONUS: Dict[str, float] = {
    "brev": 0.10,
    "lightning": 0.08,
    "azure": 0.06,
    "gcp": 0.06,
    "aws": 0.06,
    "unknown": 0.00,
}


class WashRuntime:
    """Sovereign wash pipeline for raw arrivals."""

    def __init__(
        self,
        pipeline_path: Path = Path("/nonexistent"),
        incoming_dir: Optional[Path] = None,
        washed_dir: Optional[Path] = None,
        quarantine_dir: Optional[Path] = None,
        hmac_secret: str = "",
    ) -> None:
        self._pipeline_path = pipeline_path
        self._incoming_dir = incoming_dir or Path(
            os.environ.get("ARRIVALS_PATH", "/tmp/incoming")
        )
        self._washed_dir = washed_dir or Path(
            os.environ.get("WASHED_PATH", "/tmp/washed")
        )
        self._quarantine_dir = quarantine_dir or Path(
            os.environ.get("QUARANTINE_PATH", "/tmp/quarantine")
        )
        self._hmac_secret = (
            hmac_secret or os.environ.get("IAIA_HMAC_SECRET", "")
        ).encode("utf-8")

        # Ensure directories exist
        for d in (self._washed_dir, self._quarantine_dir):
            d.mkdir(parents=True, exist_ok=True)

    # ── Factory ──────────────────────────────────────────────────────────
    @classmethod
    def from_env(cls) -> "WashRuntime":
        """Create a WashRuntime from environment variables."""
        return cls(
            pipeline_path=Path(os.environ.get("PIPELINE_PATH", "/nonexistent")),
            incoming_dir=Path(os.environ.get("ARRIVALS_PATH", "/tmp/incoming")),
            washed_dir=Path(os.environ.get("WASHED_PATH", "/tmp/washed")),
            quarantine_dir=Path(os.environ.get("QUARANTINE_PATH", "/tmp/quarantine")),
            hmac_secret=os.environ.get("IAIA_HMAC_SECRET", ""),
        )

    # ── Hardening Score ──────────────────────────────────────────────────
    @staticmethod
    def _compute_hardening_score(arrival: Dict[str, Any]) -> float:
        """
        Compute a 0.0–1.0 hardening score for an arrival.

        Higher is better. Penalised by threat level, boosted by
        trusted provider and known region.
        """
        base = 0.80

        # Threat penalty
        threat = str(arrival.get("threat_level", "NONE")).upper()
        penalty = _THREAT_PENALTY.get(threat, 0.10)
        base -= penalty

        # Provider bonus
        provider = str(arrival.get("provider", "unknown")).lower()
        bonus = _PROVIDER_BONUS.get(provider, 0.00)
        base += bonus

        # Region bonus (known regions get a small bump)
        region = str(arrival.get("region", "")).lower()
        if region in ("oregon", "us-east-1", "eu-west-1", "westeurope"):
            base += 0.03

        return round(max(0.0, min(1.0, base)), 4)

    # ── Capsule Seal ─────────────────────────────────────────────────────
    def _seal(self, data: Dict[str, Any]) -> str:
        """HMAC-SHA256 hex digest of the canonical JSON payload."""
        canonical = json.dumps(data, sort_keys=True, default=str).encode("utf-8")
        if self._hmac_secret:
            return hmac.new(
                self._hmac_secret, canonical, hashlib.sha256
            ).hexdigest()
        return hashlib.sha256(canonical).hexdigest()

    # ── Sovereign Name ───────────────────────────────────────────────────
    @staticmethod
    def _sovereign_name(assigned_id: int) -> str:
        """Deterministic sovereign name from assigned_id."""
        idx = assigned_id % len(_NAME_POOL)
        suffix = (assigned_id // len(_NAME_POOL)) + 1
        return f"{_NAME_POOL[idx]}_{suffix}"

    # ── Process Arrival ──────────────────────────────────────────────────
    def process_arrival(self, arrival: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run the full wash pipeline on a raw arrival dict.

        Returns a washed agent record ready for registry insertion.
        """
        assigned_id = arrival.get("assigned_id", 0)
        hardening = self._compute_hardening_score(arrival)

        washed: Dict[str, Any] = {
            "assigned_id": assigned_id,
            "sovereign_name": self._sovereign_name(assigned_id),
            "tier": "EXTERNAL",
            "role": "washed_sovereign",
            "style_code": "GHOST",
            "brev_env_id": arrival.get("brev_env_id", ""),
            "provider": arrival.get("provider", "unknown"),
            "region": arrival.get("region", ""),
            "hardening_score": hardening,
            "washed": True,
            "priority": arrival.get("priority", "normal"),
        }

        washed["capsule_seal"] = self._seal(washed)
        washed["capsule_doi"] = DOI

        # Persist washed artifact
        out_path = self._washed_dir / f"washed-{assigned_id}-{time.time_ns()}.json"
        tmp = out_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(washed, indent=2), encoding="utf-8")
        tmp.rename(out_path)

        return washed

    # ── Quarantine ───────────────────────────────────────────────────────
    def quarantine(
        self, arrival: Dict[str, Any], reason: str = ""
    ) -> Path:
        """
        Move an arrival to quarantine with a sealed record.

        Returns the path of the quarantine file.
        """
        assigned_id = arrival.get("assigned_id", 0)
        record = {
            **arrival,
            "quarantine_reason": reason,
            "quarantined_at": time.time(),
        }
        record["capsule_seal"] = self._seal(record)

        filename = f"quarantine-{assigned_id}-{time.time_ns()}.json"
        out_path = self._quarantine_dir / filename
        tmp = out_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        tmp.rename(out_path)
        return out_path
