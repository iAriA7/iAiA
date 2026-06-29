"""
LightningClaw Agent Service — PyraClaw Diamond Army
Role: orchestrator | GPU: H100 | Port: 8101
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
AGENT_NAME = "LightningClaw"
AGENT_ROLE = "orchestrator"
AGENT_PORT = 8101
AGENT_GPU = "H100"
AGENT_DESC = "Sovereign orchestrator — task decomposition and swarm coordination"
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
            "fleet_instance": "enterprise--pyraclaw-rag-f88f75",
            "fleet_id": "h8f02ie72",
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

class CoordinateRequest(BaseModel):
    objective: str
    agents: List[str] = Field(default_factory=list)
    strategy: str = "parallel"

@app.post("/coordinate")
async def coordinate(req: CoordinateRequest):
    """Coordinate task distribution across Diamond Army agents."""
    assignments = []
    target_agents = req.agents if req.agents else ["CodeClaw", "ScoutClaw", "AnalystClaw"]
    for agent in target_agents:
        assignments.append({
            "agent": agent,
            "objective": req.objective,
            "strategy": req.strategy,
            "assigned_at": time.time(),
        })
    seal = qdp_hash({"objective": req.objective, "assignments": assignments})
    return {"orchestrator": AGENT_NAME, "assignments": assignments, "qdp_seal": seal}

class DecomposeRequest(BaseModel):
    task: str
    depth: int = Field(default=3, ge=1, le=10)

@app.post("/decompose")
async def decompose(req: DecomposeRequest):
    """Decompose a complex task into subtasks."""
    subtasks = []
    for i in range(min(req.depth, 8)):
        subtasks.append({
            "subtask_id": f"st-{uuid.uuid4().hex[:8]}",
            "parent_task": req.task,
            "depth": i + 1,
            "status": "pending",
        })
    return {"task": req.task, "subtasks": subtasks, "decomposed_by": AGENT_NAME}


# ── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [LightningClaw] %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=AGENT_PORT,
        log_level="info",
        access_log=True,
    )
