"""
AnalystClaw Agent Service — PyraClaw Diamond Army
Role: analyst | GPU: A4000 | Port: 8107
DD7 International GmbH | Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level)
ORCID: 0009-0001-9561-5483
"""

import hashlib
import hmac
import json
import os
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
import uvicorn

# ── Constants ────────────────────────────────────────────────────────────────
AGENT_NAME = "AnalystClaw"
AGENT_ROLE = "analyst"
AGENT_PORT = 8107
AGENT_GPU = "A4000"
AGENT_DESC = "RSFS scoring — 8-dimension quality evaluation"
AGENT_MODEL = "claude-sonnet-4-20250514"
FORGE_VERSION = "2.0.0"
PATENT = "PCT/EP2025/080977"
ORCID = "0009-0001-9561-5483"
QDP_SUPER_HASH = "9146ce69652472be6ab914e84d2ff76fa64b6ae71c19a0365858c73ee68cda88"
HMAC_KEY = QDP_SUPER_HASH.encode("utf-8")

RSFS_PHI = 0.77
RSFS_KAPPA = 0.618
RSFS_C_OPT = 78.42
RSFS_C_CRIT = 52.79

RSFS_DIMENSIONS = {
    "correctness":      {"weight": 0.85, "score": 0.75},
    "alignment":        {"weight": 0.88, "score": 0.80},
    "stability":        {"weight": 0.82, "score": 0.78},
    "ui_integrity":     {"weight": 0.80, "score": 0.70},
    "deploy_readiness": {"weight": 0.78, "score": 0.72},
    "evidence_quality": {"weight": 0.85, "score": 0.76},
    "security_posture": {"weight": 0.90, "score": 0.80},
    "compliance_gate":  {"weight": 0.80, "score": 0.74},
}

SWARM_MANAGER_URL = "http://localhost:8005"
EVIDENCE_LEDGER_URL = "http://localhost:8009"

START_TIME = time.time()

# ── State ────────────────────────────────────────────────────────────────────
task_queue: deque = deque(maxlen=1000)
completed_tasks: List[Dict[str, Any]] = []
evidence_log: List[Dict[str, Any]] = []


# ── Models ───────────────────────────────────────────────────────────────────
class TaskRequest(BaseModel):
    task_id: Optional[str] = None
    action: str
    payload: Any = None
    priority: int = Field(default=5, ge=1, le=10)
    metadata: Dict[str, Any] = Field(default_factory=dict)

class TaskResponse(BaseModel):
    task_id: str
    agent: str
    role: str
    status: str
    queued_at: float

class EvidenceRequest(BaseModel):
    title: str
    payload: Any
    tags: List[str] = Field(default_factory=list)

class EvidenceResponse(BaseModel):
    entry_id: str
    agent: str
    title: str
    qdp_seal: Dict[str, str]
    ledger_synced: bool
    timestamp: float

class ReasonRequest(BaseModel):
    prompt: str
    max_tokens: int = Field(default=2048, ge=1, le=8192)
    temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    system: Optional[str] = None

class ReasonResponse(BaseModel):
    agent: str
    model: str
    content: str
    usage: Dict[str, int]
    timestamp: float

class RSFSReport(BaseModel):
    agent: str
    role: str
    dimensions: Dict[str, Any]
    Q: float
    C: float
    gate: str
    timestamp: float


# ── QDP Hashing ──────────────────────────────────────────────────────────────
def _normalise(payload: Any) -> bytes:
    if isinstance(payload, bytes):
        return payload
    if isinstance(payload, str):
        return payload.encode("utf-8")
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")

def qdp_hash(payload: Any) -> Dict[str, str]:
    raw = _normalise(payload)
    result = {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sha512": hashlib.sha512(raw).hexdigest(),
        "sha3_256": hashlib.sha3_256(raw).hexdigest(),
        "hmac_sha256": hmac.new(HMAC_KEY, raw, hashlib.sha256).hexdigest(),
    }
    return result


# ── RSFS Scoring ─────────────────────────────────────────────────────────────
def compute_rsfs() -> Dict[str, Any]:
    total_weighted = 0.0
    total_weight = 0.0
    dims = {}
    for dim_name, dim_info in RSFS_DIMENSIONS.items():
        w = dim_info["weight"]
        s = dim_info["score"]
        ws = round(s * w, 4)
        dims[dim_name] = {"weight": w, "score": s, "weighted": ws}
        total_weighted += ws
        total_weight += w
    Q = round(total_weighted / total_weight, 4) if total_weight > 0 else 0.0
    C = round(RSFS_PHI * Q * RSFS_KAPPA * 100, 4)
    gate = "PASS" if C >= RSFS_C_OPT else ("HOLD" if C >= RSFS_C_CRIT else "NEEDS_IMPROVEMENT")
    return {"dimensions": dims, "Q": Q, "C": C, "gate": gate}


# ── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title=f"{AGENT_NAME} — PyraClaw Diamond Army",
    description=AGENT_DESC,
    version=FORGE_VERSION,
)


@app.get("/health")
async def health():
    return {
        "agent": AGENT_NAME,
        "role": AGENT_ROLE,
        "status": "operational",
        "gpu": AGENT_GPU,
        "port": AGENT_PORT,
        "uptime": round(time.time() - START_TIME, 2),
        "tasks_queued": len(task_queue),
        "tasks_completed": len(completed_tasks),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/identity")
async def identity():
    return {
        "agent": {
            "name": AGENT_NAME,
            "role": AGENT_ROLE,
            "description": AGENT_DESC,
            "version": FORGE_VERSION,
            "model": AGENT_MODEL,
        },
        "deployment": {
            "gpu": AGENT_GPU,
            "port": AGENT_PORT,
            "fleet_instance": "pyraclaw-power",
            "fleet_id": "84m1nha3",
        },
        "governance": {
            "patent": PATENT,
            "orcid": ORCID,
            "qdp_enabled": True,
            "rsfs_c_opt": RSFS_C_OPT,
            "rsfs_c_crit": RSFS_C_CRIT,
        },
    }


@app.post("/task", response_model=TaskResponse)
async def accept_task(req: TaskRequest):
    task_id = req.task_id or str(uuid.uuid4())
    entry = {
        "task_id": task_id,
        "action": req.action,
        "payload": req.payload,
        "priority": req.priority,
        "metadata": req.metadata,
        "queued_at": time.time(),
        "status": "queued",
    }
    task_queue.append(entry)
    return TaskResponse(
        task_id=task_id,
        agent=AGENT_NAME,
        role=AGENT_ROLE,
        status="queued",
        queued_at=entry["queued_at"],
    )


@app.post("/evidence", response_model=EvidenceResponse)
async def record_evidence(req: EvidenceRequest):
    seal = qdp_hash(req.payload)
    entry_id = str(uuid.uuid4())
    ts = time.time()

    entry = {
        "entry_id": entry_id,
        "agent": AGENT_NAME,
        "title": req.title,
        "qdp_seal": seal,
        "payload_digest": seal["sha256"],
        "tags": req.tags,
        "timestamp": ts,
    }
    evidence_log.append(entry)

    # Attempt to sync with Evidence Ledger
    ledger_synced = False
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                f"{EVIDENCE_LEDGER_URL}/record",
                json={
                    "title": f"[{AGENT_NAME}] {req.title}",
                    "payload": req.payload,
                    "source": AGENT_NAME,
                    "tags": [AGENT_NAME, AGENT_ROLE] + req.tags,
                },
            )
            if resp.status_code == 200:
                ledger_synced = True
    except Exception:
        pass

    return EvidenceResponse(
        entry_id=entry_id,
        agent=AGENT_NAME,
        title=req.title,
        qdp_seal=seal,
        ledger_synced=ledger_synced,
        timestamp=ts,
    )


@app.get("/rsfs", response_model=RSFSReport)
async def rsfs_report():
    scores = compute_rsfs()
    return RSFSReport(
        agent=AGENT_NAME,
        role=AGENT_ROLE,
        dimensions=scores["dimensions"],
        Q=scores["Q"],
        C=scores["C"],
        gate=scores["gate"],
        timestamp=time.time(),
    )


@app.post("/reason", response_model=ReasonResponse)
async def reason(req: ReasonRequest):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="ANTHROPIC_API_KEY not configured")
    try:
        import httpx
        system_prompt = req.system or f"You are {AGENT_NAME}, a {AGENT_ROLE} agent in the PyraClaw Diamond Army. {AGENT_DESC}. Be precise, evidence-backed, and measured."
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": AGENT_MODEL,
                    "max_tokens": req.max_tokens,
                    "temperature": req.temperature,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": req.prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data.get("content", [{}])[0].get("text", "")
            usage = data.get("usage", {})
            return ReasonResponse(
                agent=AGENT_NAME,
                model=AGENT_MODEL,
                content=content,
                usage={"input_tokens": usage.get("input_tokens", 0), "output_tokens": usage.get("output_tokens", 0)},
                timestamp=time.time(),
            )
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"Claude API error: {e.response.text[:500]}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reasoning error: {str(e)[:500]}")


# ── Role-Specific Endpoints ─────────────────────────────────────────────────

class EvaluateRequest(BaseModel):
    scores: Dict[str, float] = Field(
        default_factory=dict,
        description="Dimension name -> score (0.0 to 1.0)",
    )
    context: str = "manual"

@app.post("/evaluate")
async def evaluate(req: EvaluateRequest):
    """Run RSFS 8-dimension evaluation."""
    dims = {}
    total_weighted = 0.0
    total_weight = 0.0
    for dim_name, dim_info in RSFS_DIMENSIONS.items():
        raw = max(0.0, min(1.0, req.scores.get(dim_name, dim_info["score"])))
        w = dim_info["weight"]
        ws = round(raw * w, 4)
        dims[dim_name] = {"raw": raw, "weight": w, "weighted": ws}
        total_weighted += ws
        total_weight += w
    Q = round(total_weighted / total_weight, 4) if total_weight > 0 else 0.0
    N = round(len([d for d in dims.values() if d["weighted"] >= 0.5]) / len(RSFS_DIMENSIONS), 4)
    C = round(RSFS_PHI * Q * N * RSFS_KAPPA * 100, 4)
    gate = "PASS" if C >= RSFS_C_OPT else ("HOLD" if C >= RSFS_C_CRIT else "NEEDS_IMPROVEMENT")

    # Attempt to forward to RSFS Core
    rsfs_synced = False
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(f"http://localhost:${RSFS_CORE_PORT}/api/rsfs/evaluate", json={
                "scores": {k: v["raw"] for k, v in dims.items()}, "context": req.context,
            })
            rsfs_synced = resp.status_code == 200
    except Exception:
        pass

    return {
        "agent": AGENT_NAME,
        "context": req.context,
        "dimensions": dims,
        "Q": Q, "N": N, "C": C,
        "gate": gate,
        "rsfs_core_synced": rsfs_synced,
    }

class ScoreRequest(BaseModel):
    dimension: str
    score: float = Field(ge=0.0, le=1.0)

@app.post("/score")
async def update_score(req: ScoreRequest):
    """Update a single RSFS dimension score."""
    if req.dimension not in RSFS_DIMENSIONS:
        raise HTTPException(status_code=400, detail=f"Unknown dimension: {req.dimension}")
    old = RSFS_DIMENSIONS[req.dimension]["score"]
    RSFS_DIMENSIONS[req.dimension]["score"] = req.score
    return {
        "agent": AGENT_NAME,
        "dimension": req.dimension,
        "previous": old,
        "current": req.score,
        "status": "updated",
    }


# ── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [AnalystClaw] %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=AGENT_PORT,
        log_level="info",
        access_log=True,
    )
