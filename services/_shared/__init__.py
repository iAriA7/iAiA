"""Shared helpers for PyRaClaw services.

Single source of truth for QDP sealing and RSFS scoring. Imported by every
FastAPI service that emits evidence (orchestrator, obms, swarm-manager) and
re-exported by cli/pyraclaw.py for backwards compatibility.
"""

from .seal import (
    C_CRIT,
    C_OPT,
    KAPPA,
    ORCID,
    PATENT,
    PHI_TARGET,
    PROJECT,
    QDP_VERSION,
    SUPER_HASH,
    qdp_seal,
    quad_hash,
    rsfs_score,
)

__all__ = [
    "C_CRIT",
    "C_OPT",
    "KAPPA",
    "ORCID",
    "PATENT",
    "PHI_TARGET",
    "PROJECT",
    "QDP_VERSION",
    "SUPER_HASH",
    "qdp_seal",
    "quad_hash",
    "rsfs_score",
]
