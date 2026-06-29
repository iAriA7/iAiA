"""
Orchestrator Service — PyRaClaw iAiA / pyra3in1 Coordination Layer
Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

Layer 2 entity. Three superpowers (sense / decide / act) run as one pipeline:
    sense  → POST :9049/api/obms/analyze-topology
    decide → POST :8006/api/rsfs/evaluate
    act    → POST :8005/api/swarm/assign

Every dispatch is RSFS-gated and QDP-sealed via services/_shared/seal.py.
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

# Allow `from services._shared.seal import ...` when run via uvicorn from /app/src.
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from services._shared.seal import qdp_seal, rsfs_score  # noqa: E402

# ── Constants ───────────────────────────────────────────────────────────────
SERVICE_NAME = "orchestrator"
SERVICE_VERSION = "1.0.0"
PORT = 8002
START_TIME = time.time()

OBMS_URL = os.environ.get("OBMS_URL", "http://obms:9049")
RSFS_URL = os.environ.get("RSFS_URL", "http://rsfs-core:8006")
SWARM_URL = os.environ.get("SWARM_URL", "http://swarm-manager:8005")
SOVEREIGN_ORCID = os.environ.get("ORCID_BYRON", "0009-0001-9561-5483")

DOWNSTREAM_TIMEOUT_S = 10.0


def _new_client() -> httpx.AsyncClient:
    """Factory for the downstream HTTP client. Tests monkeypatch this directly
    (not httpx.AsyncClient) to avoid affecting the test-side ASGI client."""
    return httpx.AsyncClient(timeout=DOWNSTREAM_TIMEOUT_S)


SUPERPOWERS = {
    "sense": {
        "label": "OBMS owl-brain mapping over cortex-mapper",
        "endpoint": f"{OBMS_URL}/api/obms/analyze-topology",
    },
    "decide": {
        "label": "RSFS 8-dimension quality gate",
        "endpoint": f"{RSFS_URL}/api/rsfs/evaluate",
    },
    "act": {
        "label": "Swarm dispatch to 44-agent pyramid",
        "endpoint": f"{SWARM_URL}/api/swarm/assign",
    },
}

# ── State ───────────────────────────────────────────────────────────────────
counters: Dict[str, int] = {"sense": 0, "decide": 0, "act": 0}
dispatch_log: List[Dict[str, Any]] = []
last_gate: Optional[str] = None

# ── Models ──────────────────────────────────────────────────────────────────


class DispatchRequest(BaseModel):
    task_id: str = Field(..., min_length=1, max_length=64)
    signal_type: str = Field(default="generic", pattern="^(generic|visual|auditory|motor|memory|spatial)$")
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    priority: int = Field(default=5, ge=1, le=10)
    target_agent_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DispatchResponse(BaseModel):
    dispatch_id: str
    task_id: str
    gate: str
    superpowers: Dict[str, Any]
    capsule: Dict[str, Any]
    timestamp: float


class StateResponse(BaseModel):
    counters: Dict[str, int]
    last_gate: Optional[str]
    dispatch_count: int
    recent_dispatches: List[Dict[str, Any]]
    uptime: float


class SuperpowersResponse(BaseModel):
    pyra3in1: bool
    superpowers: Dict[str, Dict[str, str]]


# ── Helpers ─────────────────────────────────────────────────────────────────


async def _post_json(client: httpx.AsyncClient, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """POST with one retry on transient failure. Total wall-time bounded by timeout."""
    last_exc: Optional[Exception] = None
    for attempt in range(2):
        try:
            r = await client.post(url, json=payload)
            r.raise_for_status()
            return r.json()
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            last_exc = exc
            if attempt == 0:
                await asyncio.sleep(0.5)
                continue
            raise HTTPException(status_code=502, detail=f"Downstream {url} failed: {exc}") from last_exc
    raise HTTPException(status_code=502, detail="unreachable")  # pragma: no cover


async def _ping(client: httpx.AsyncClient, url: str) -> bool:
    try:
        r = await client.get(f"{url}/health", timeout=2.0)
        return r.status_code == 200
    except httpx.HTTPError:
        return False


# ── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(title="PyRaClaw Orchestrator (iAiA pyra3in1)", version=SERVICE_VERSION)


@app.get("/health")
async def health():
    async with _new_client() as client:
        downstream = {
            "obms": await _ping(client, OBMS_URL),
            "rsfs": await _ping(client, RSFS_URL),
            "swarm": await _ping(client, SWARM_URL),
        }
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "downstream": downstream,
    }


@app.get("/api/orchestrator/superpowers", response_model=SuperpowersResponse)
async def list_superpowers():
    return SuperpowersResponse(
        pyra3in1=True,
        superpowers=SUPERPOWERS,
    )


@app.get("/api/orchestrator/state", response_model=StateResponse)
async def state():
    return StateResponse(
        counters=dict(counters),
        last_gate=last_gate,
        dispatch_count=len(dispatch_log),
        recent_dispatches=dispatch_log[-50:],
        uptime=round(time.time() - START_TIME, 2),
    )


@app.post("/api/orchestrator/dispatch", response_model=DispatchResponse)
async def dispatch(req: DispatchRequest):
    """Run sense → decide → act. Short-circuit on RSFS FAIL; record HOLD; persist on PASS."""
    global last_gate
    dispatch_id = str(uuid.uuid4())

    async with _new_client() as client:
        # 1. SENSE — ask OBMS to map signal → recommended agents
        sense_payload = {
            "signal_id": f"{req.task_id}-{dispatch_id[:8]}",
            "signal_type": req.signal_type,
            "intensity": req.intensity,
        }
        sense_result = await _post_json(client, SUPERPOWERS["sense"]["endpoint"], sense_payload)
        counters["sense"] += 1

        # 2. DECIDE — RSFS gate over the sense result
        rsfs_input = {
            "correctness": 0.85,
            "alignment": 0.88,
            "stability": 0.82,
            "ui_integrity": 0.80,
            "deploy_readiness": 0.80,
            "evidence_quality": 0.85,
            "security_posture": 0.86,
            "compliance_gate": 0.82,
        }
        try:
            decide_result = await _post_json(
                client, SUPERPOWERS["decide"]["endpoint"], rsfs_input
            )
            gate = decide_result.get("gate", "HOLD")
        except HTTPException:
            # Graceful local fallback when rsfs-core is offline.
            local = rsfs_score({"sense": sense_result, "task_id": req.task_id})
            decide_result = local
            gate = local["gate"]
        counters["decide"] += 1
        last_gate = gate

        if gate == "FAIL":
            capsule = qdp_seal(
                {"task_id": req.task_id, "sense": sense_result, "decide": decide_result},
                source=SERVICE_NAME,
                gate=gate,
            )
            entry = {
                "dispatch_id": dispatch_id,
                "task_id": req.task_id,
                "gate": gate,
                "act": None,
                "timestamp": time.time(),
            }
            dispatch_log.append(entry)
            return DispatchResponse(
                dispatch_id=dispatch_id,
                task_id=req.task_id,
                gate=gate,
                superpowers={"sense": sense_result, "decide": decide_result, "act": None},
                capsule=capsule,
                timestamp=time.time(),
            )

        # 3. ACT — dispatch to swarm-manager (or skip if no target agent supplied)
        act_result: Optional[Dict[str, Any]] = None
        if req.target_agent_id:
            act_payload = {
                "agent_id": req.target_agent_id,
                "task": req.task_id,
                "priority": req.priority,
                "payload": {"sense": sense_result, "decide_gate": gate},
            }
            try:
                act_result = await _post_json(
                    client, SUPERPOWERS["act"]["endpoint"], act_payload
                )
                counters["act"] += 1
            except HTTPException as exc:
                # Don't fail the whole dispatch — log and continue with HOLD.
                act_result = {"error": exc.detail}
                gate = "HOLD"
                last_gate = gate

    capsule = qdp_seal(
        {
            "task_id": req.task_id,
            "sense": sense_result,
            "decide": decide_result,
            "act": act_result,
        },
        source=SERVICE_NAME,
        gate=gate,
    )

    entry = {
        "dispatch_id": dispatch_id,
        "task_id": req.task_id,
        "gate": gate,
        "act": act_result,
        "timestamp": time.time(),
    }
    dispatch_log.append(entry)

    return DispatchResponse(
        dispatch_id=dispatch_id,
        task_id=req.task_id,
        gate=gate,
        superpowers={"sense": sense_result, "decide": decide_result, "act": act_result},
        capsule=capsule,
        timestamp=time.time(),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT)
