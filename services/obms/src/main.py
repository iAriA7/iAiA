"""
OBMS — Owl Brain Mapping System
Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

Bridges cortex-mapper (port 9046) into the orchestrator's `sense` superpower.
OBMS does NOT redefine the cortical / owl topology — it fetches it from
cortex-mapper at first request and caches it in-process. Only the
owl-region → swarm-role recommendation table lives here.
"""

import asyncio
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from services._shared.seal import qdp_seal, rsfs_score  # noqa: E402

# ── Constants ───────────────────────────────────────────────────────────────
SERVICE_NAME = "obms"
SERVICE_VERSION = "1.0.0"
PORT = 9049
START_TIME = time.time()

CORTEX_URL = os.environ.get("CORTEX_URL", "http://cortex-mapper:9046")
DOWNSTREAM_TIMEOUT_S = 10.0


def _new_client() -> httpx.AsyncClient:
    """Factory for the downstream HTTP client. Tests monkeypatch this directly."""
    return httpx.AsyncClient(timeout=DOWNSTREAM_TIMEOUT_S)

# Owl region → recommended swarm roles (single source of truth for OBMS).
# Roles must exist in services/swarm-manager/src/main.py:ROLES.
OWL_REGION_TO_ROLES: Dict[str, List[str]] = {
    "owl-vision-l": ["scout", "validator"],
    "owl-vision-r": ["scout", "validator"],
    "owl-auditory-l": ["bridge", "router"],
    "owl-auditory-r": ["bridge", "router"],
    "owl-spatial": ["scout", "router"],
    "owl-temporal": ["worker", "analyst"],
    "owl-memory": ["analyst", "validator"],
    "owl-instinct": ["guardian", "orchestrator"],
}

# ── State ───────────────────────────────────────────────────────────────────
_topology_cache: Optional[Dict[str, Any]] = None
_topology_lock = asyncio.Lock()

# ── Models ──────────────────────────────────────────────────────────────────


class AnalyzeRequest(BaseModel):
    signal_id: str = Field(..., min_length=1, max_length=128)
    signal_type: str = Field(default="generic", pattern="^(generic|visual|auditory|motor|memory|spatial)$")
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AnalyzeResponse(BaseModel):
    map_id: str
    signal_id: str
    cortex_response: Dict[str, Any]
    recommended_agents: List[str]
    dominant_owl_region: str
    phi: float
    gate: str
    capsule: Dict[str, Any]
    timestamp: float


class RouteRequest(AnalyzeRequest):
    task_id: str = Field(..., min_length=1, max_length=64)


class OwlBrainResponse(BaseModel):
    cortical_layers: Dict[str, Any]
    owl_topology: Dict[str, List[str]]
    region_role_map: Dict[str, List[str]]
    total_layers: int
    total_owl_regions: int
    cache_state: str


# ── Helpers ─────────────────────────────────────────────────────────────────


async def _fetch_topology(client: httpx.AsyncClient) -> Dict[str, Any]:
    r = await client.get(f"{CORTEX_URL}/api/cortex/topology")
    r.raise_for_status()
    return r.json()


async def _ensure_topology_cache(client: httpx.AsyncClient) -> Dict[str, Any]:
    global _topology_cache
    if _topology_cache is not None:
        return _topology_cache
    async with _topology_lock:
        if _topology_cache is None:
            try:
                _topology_cache = await _fetch_topology(client)
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                raise HTTPException(
                    status_code=503,
                    detail=f"cortex-mapper unreachable at {CORTEX_URL}: {exc}",
                )
    return _topology_cache


def _dominant_owl_region(activations: List[Dict[str, Any]]) -> str:
    if not activations:
        return "owl-instinct"
    return max(activations, key=lambda a: a.get("activation", 0.0))["owl_region"]


def _recommend_agents(owl_region: str) -> List[str]:
    return list(OWL_REGION_TO_ROLES.get(owl_region, ["worker"]))


# ── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(title="PyRaClaw OBMS — Owl Brain Mapping System", version=SERVICE_VERSION)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "cache_state": "populated" if _topology_cache is not None else "cold",
    }


@app.get("/api/obms/owl-brain", response_model=OwlBrainResponse)
async def owl_brain():
    async with _new_client() as client:
        topology = await _ensure_topology_cache(client)

    return OwlBrainResponse(
        cortical_layers=topology.get("cortical_layers", {}),
        owl_topology=topology.get("owl_topology", {}),
        region_role_map=OWL_REGION_TO_ROLES,
        total_layers=topology.get("total_layers", 0),
        total_owl_regions=topology.get("total_owl_regions", 0),
        cache_state="populated",
    )


@app.post("/api/obms/analyze-topology", response_model=AnalyzeResponse)
async def analyze_topology(req: AnalyzeRequest):
    async with _new_client() as client:
        # Warm cache so the response can include topology context indirectly
        # (also smokes cortex-mapper liveness early).
        await _ensure_topology_cache(client)

        cortex_payload = {
            "signal_id": req.signal_id,
            "signal_type": req.signal_type,
            "intensity": req.intensity,
            "metadata": req.metadata,
        }
        try:
            r = await client.post(f"{CORTEX_URL}/api/cortex/map", json=cortex_payload)
            r.raise_for_status()
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            raise HTTPException(status_code=502, detail=f"cortex-mapper /map failed: {exc}")
        cortex_resp = r.json()

    activations = cortex_resp.get("activations", [])
    owl_region = _dominant_owl_region(activations)
    agents = _recommend_agents(owl_region)

    rsfs = rsfs_score({"signal_id": req.signal_id, "owl_region": owl_region, "agents": agents})
    capsule = qdp_seal(
        {
            "signal_id": req.signal_id,
            "cortex_response": cortex_resp,
            "owl_region": owl_region,
            "recommended_agents": agents,
        },
        source=SERVICE_NAME,
        gate=rsfs["gate"],
    )

    return AnalyzeResponse(
        map_id=str(uuid.uuid4()),
        signal_id=req.signal_id,
        cortex_response=cortex_resp,
        recommended_agents=agents,
        dominant_owl_region=owl_region,
        phi=rsfs["phi"],
        gate=rsfs["gate"],
        capsule=capsule,
        timestamp=time.time(),
    )


@app.post("/api/obms/route-signal", response_model=AnalyzeResponse)
async def route_signal(req: RouteRequest):
    """Thin wrapper used by the orchestrator's `sense` superpower.
    Adds task_id to the capsule so dispatches stay traceable end-to-end."""
    base = await analyze_topology(AnalyzeRequest(
        signal_id=req.signal_id,
        signal_type=req.signal_type,
        intensity=req.intensity,
        metadata={**req.metadata, "task_id": req.task_id},
    ))
    base.capsule = {**base.capsule, "task_id": req.task_id}
    return base


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT)
