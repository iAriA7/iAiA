"""
iAiAA_byronic-azure_portal_guardian_angel — PyRaClaw Top Orchestrator
pyraneo: neo-cortical eagle_eye + owl-brain-mapped precision executor
Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

Responsibilities:
  • Eagle-eye precision monitoring across the full p101 service stack
  • pyraConfidence scoring (phi-score via QDP constants)
  • Owl-brain-mapped task routing: neural-mesh → swarm-manager → cortex-mapper
  • Top orchestrator: coordinates all PyraClaw services
  • Beta-testing facility: full stack sweep with sealed confidence report
"""

import asyncio
import hashlib
import json
import time
import uuid
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# ── Identity ────────────────────────────────────────────────────────────────
AGENT_ID = "iAiAA_byronic-azure_portal_guardian_angel"
SERVICE_NAME = "orchestrator"
SERVICE_VERSION = "1.0.0"
PORT = 8002
START_TIME = time.time()
PATENT = "PCT/EP2025/080977"
ORCID = "0009-0001-9561-5483"

# ── pyraConfidence constants (mirrors QDP / RSFS) ───────────────────────────
PHI_TARGET = 0.77
KAPPA = 0.618
PHI_KAPPA = PHI_TARGET * KAPPA          # 0.47586 — precomputed scalar
C_CRIT = 52.79
C_OPT = 78.42
LATENCY_THRESHOLD_MS = 500              # pipeline step latency budget (ms)

# ── Service registry (p101 full stack) ──────────────────────────────────────
P101_STACK: Dict[str, Dict[str, Any]] = {
    "freedom-engine":    {"host": "freedom-engine",    "port": 8001,  "tier": "sovereign"},
    "swarm-manager":     {"host": "swarm-manager",     "port": 8005,  "tier": "agent"},
    "rsfs-core":         {"host": "rsfs-core",         "port": 8006,  "tier": "scoring"},
    "evidence-ledger":   {"host": "evidence-ledger",   "port": 8009,  "tier": "audit"},
    "neural-mesh":       {"host": "neural-mesh",       "port": 9044,  "tier": "routing"},
    "frequency-engine":  {"host": "frequency-engine",  "port": 9045,  "tier": "coherence"},
    "cortex-mapper":     {"host": "cortex-mapper",     "port": 9046,  "tier": "neocortex"},
    "lorawan-bridge":    {"host": "lorawan-bridge",    "port": 9047,  "tier": "iot"},
    "fractal-forge":     {"host": "fractal-forge",     "port": 9048,  "tier": "codec"},
    "customer-assistant":{"host": "customer-assistant","port": 8010,  "tier": "interface"},
}

# Canonical execution pipeline (owl-brain-mapped order)
OWL_PIPELINE: List[str] = [
    "neural-mesh",      # L1 – input gating / channel routing
    "cortex-mapper",    # L2/L3 – pattern recognition + lateral association
    "frequency-engine", # L4 – thalamic coherence relay
    "swarm-manager",    # L5 – motor output / agent execution
    "rsfs-core",        # L6 – feedback modulation + scoring
    "evidence-ledger",  # audit seal
]

# ── In-memory state ──────────────────────────────────────────────────────────
execution_log: List[Dict[str, Any]] = []
beta_reports:  List[Dict[str, Any]] = []

# ── Models ───────────────────────────────────────────────────────────────────

class ServiceStatus(BaseModel):
    name: str
    tier: str
    url: str
    healthy: bool
    latency_ms: Optional[float]
    detail: Optional[str]

class PyraConfidence(BaseModel):
    C: float
    Q: float
    N: float
    T: float
    phi: float
    kappa: float
    gate: str
    services_healthy: int
    services_total: int

class EagleEyeReport(BaseModel):
    report_id: str
    agent: str
    timestamp: float
    stack_status: List[ServiceStatus]
    pyra_confidence: PyraConfidence
    stack_seal: str

class OrchestrationRequest(BaseModel):
    task: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    pipeline: Optional[List[str]] = None
    priority: int = Field(default=5, ge=1, le=10)
    metadata: Dict[str, Any] = Field(default_factory=dict)

class PipelineStep(BaseModel):
    step: int
    service: str
    status: str
    latency_ms: float
    response_summary: Optional[str]

class OrchestrationResult(BaseModel):
    execution_id: str
    task: str
    agent: str
    pipeline_used: List[str]
    steps: List[PipelineStep]
    pyra_confidence: PyraConfidence
    seal: str
    completed_at: float

class BetaTestRequest(BaseModel):
    scope: str = Field(default="full", pattern="^(full|tier|service)$")
    target: Optional[str] = None
    include_pipeline_smoke: bool = True

class BetaTestReport(BaseModel):
    report_id: str
    agent: str
    scope: str
    timestamp: float
    stack_status: List[ServiceStatus]
    pipeline_smoke: Optional[List[PipelineStep]]
    pyra_confidence: PyraConfidence
    verdict: str
    seal: str

# ── pyraConfidence logic ─────────────────────────────────────────────────────

def _compute_pyra_confidence(
    services_healthy: int,
    services_total: int,
    pipeline_steps: Optional[List[PipelineStep]] = None,
) -> PyraConfidence:
    """
    Q = service health ratio (0-1)
    N = pipeline execution ratio (0-1); 1.0 when no pipeline run
    T = precision ratio: fraction of steps with latency < 500 ms; 1.0 when no steps
    """
    Q = services_healthy / max(services_total, 1)

    if pipeline_steps:
        passed = sum(1 for s in pipeline_steps if s.status == "ok")
        N = passed / max(len(pipeline_steps), 1)
        fast = sum(1 for s in pipeline_steps if s.latency_ms < LATENCY_THRESHOLD_MS)
        T = fast / max(len(pipeline_steps), 1)
    else:
        N = 1.0
        T = 1.0

    C = round(PHI_KAPPA * Q * N * T, 4)

    if C >= C_OPT:
        gate = "OPTIMAL"
    elif C >= C_CRIT:
        gate = "PASS"
    else:
        gate = "FAIL"

    return PyraConfidence(
        C=C, Q=round(Q, 4), N=round(N, 4), T=round(T, 4),
        phi=PHI_TARGET, kappa=KAPPA, gate=gate,
        services_healthy=services_healthy, services_total=services_total,
    )

# ── QDP micro-seal (eagle-eye proof stamp) ───────────────────────────────────

def _seal(payload: Any) -> str:
    """Four-layer QDP seal: SHA-256 + SHA-512 + SHA3-256 + SHA3-512 (16 hex chars each)."""
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    s256   = hashlib.sha256(raw).hexdigest()
    s512   = hashlib.sha512(raw).hexdigest()
    s3256  = hashlib.sha3_256(raw).hexdigest()
    s3512  = hashlib.sha3_512(raw).hexdigest()
    return s256[:16] + s512[:16] + s3256[:16] + s3512[:16]

# ── HTTP helpers ─────────────────────────────────────────────────────────────

async def _health_check(client: httpx.AsyncClient, name: str, info: Dict[str, Any]) -> ServiceStatus:
    url = f"http://{info['host']}:{info['port']}/health"
    t0 = time.time()
    try:
        r = await client.get(url, timeout=5.0)
        latency_ms = round((time.time() - t0) * 1000, 2)
        healthy = r.status_code == 200
        detail = r.json().get("status", "unknown") if healthy else f"HTTP {r.status_code}"
    except Exception as exc:
        latency_ms = round((time.time() - t0) * 1000, 2)
        healthy = False
        detail = str(exc)[:80]
    return ServiceStatus(
        name=name, tier=info["tier"], url=url,
        healthy=healthy, latency_ms=latency_ms, detail=detail,
    )

async def _sweep_stack(
    client: httpx.AsyncClient,
    scope: str = "full",
    target_tier: Optional[str] = None,
    target_service: Optional[str] = None,
) -> List[ServiceStatus]:
    tasks = []
    for name, info in P101_STACK.items():
        if scope == "tier" and info["tier"] != target_tier:
            continue
        if scope == "service" and name != target_service:
            continue
        tasks.append(_health_check(client, name, info))
    return list(await asyncio.gather(*tasks))

async def _run_pipeline_smoke(
    client: httpx.AsyncClient,
    pipeline: List[str],
    task: str,
    payload: Dict[str, Any],
) -> List[PipelineStep]:
    """
    Lightweight smoke-test: call /health on each pipeline service in order.
    Full task routing requires live service endpoints; health-based smoke
    proves reachability and latency without side-effects.
    """
    steps: List[PipelineStep] = []
    for idx, svc in enumerate(pipeline):
        info = P101_STACK.get(svc)
        if not info:
            steps.append(PipelineStep(
                step=idx + 1, service=svc, status="unknown",
                latency_ms=0.0, response_summary="service not in registry",
            ))
            continue
        status_obj = await _health_check(client, svc, info)
        steps.append(PipelineStep(
            step=idx + 1,
            service=svc,
            status="ok" if status_obj.healthy else "unreachable",
            latency_ms=status_obj.latency_ms or 0.0,
            response_summary=status_obj.detail,
        ))
    return steps

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="PyRaClaw Orchestrator — iAiAA_byronic-azure_portal_guardian_angel",
    version=SERVICE_VERSION,
    description=(
        "pyraneo top orchestrator: precision, execution, pyraConfidence. "
        "Neo-cortical eagle_eye + owl-brain-mapped routing."
    ),
)

# ── /health ───────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "agent": AGENT_ID,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "patent": PATENT,
        "orcid": ORCID,
    }

# ── /api/eagle-eye ────────────────────────────────────────────────────────────

@app.get("/api/eagle-eye", response_model=EagleEyeReport)
async def eagle_eye():
    """
    Precision sweep of the full p101 stack.
    Returns per-service health, latencies, and pyraConfidence score.
    """
    async with httpx.AsyncClient() as client:
        stack_status = await _sweep_stack(client)

    healthy = sum(1 for s in stack_status if s.healthy)
    pc = _compute_pyra_confidence(healthy, len(stack_status))

    now = time.time()
    payload_for_seal = {
        "agent": AGENT_ID,
        "timestamp": now,
        "healthy": healthy,
        "total": len(stack_status),
        "C": pc.C,
    }
    report = EagleEyeReport(
        report_id=str(uuid.uuid4()),
        agent=AGENT_ID,
        timestamp=now,
        stack_status=stack_status,
        pyra_confidence=pc,
        stack_seal=_seal(payload_for_seal),
    )
    return report

# ── /api/orchestrate ──────────────────────────────────────────────────────────

@app.post("/api/orchestrate", response_model=OrchestrationResult)
async def orchestrate(req: OrchestrationRequest):
    """
    Execute a task through the owl-brain-mapped pipeline.
    Computes pyraConfidence from service health + pipeline execution metrics.
    """
    pipeline = req.pipeline if req.pipeline else OWL_PIPELINE

    async with httpx.AsyncClient() as client:
        # Eagle-eye health sweep (background intelligence)
        stack_status = await _sweep_stack(client)
        healthy = sum(1 for s in stack_status if s.healthy)

        # Run pipeline smoke (reachability + latency for each stage)
        steps = await _run_pipeline_smoke(client, pipeline, req.task, req.payload)

    pc = _compute_pyra_confidence(healthy, len(stack_status), steps)

    execution_id = str(uuid.uuid4())
    result = OrchestrationResult(
        execution_id=execution_id,
        task=req.task,
        agent=AGENT_ID,
        pipeline_used=pipeline,
        steps=steps,
        pyra_confidence=pc,
        seal=_seal({
            "execution_id": execution_id,
            "task": req.task,
            "C": pc.C,
            "gate": pc.gate,
        }),
        completed_at=time.time(),
    )
    execution_log.append(result.model_dump())
    return result

# ── /api/pyraneo/beta-test ────────────────────────────────────────────────────

@app.post("/api/pyraneo/beta-test", response_model=BetaTestReport)
async def beta_test(req: BetaTestRequest):
    """
    Beta-testing facility for the p101 full stack.
    Sweeps services, optionally runs pipeline smoke-test,
    computes pyraConfidence, and returns a QDP-sealed report.
    """
    async with httpx.AsyncClient() as client:
        stack_status = await _sweep_stack(
            client,
            scope=req.scope,
            target_tier=req.target if req.scope == "tier" else None,
            target_service=req.target if req.scope == "service" else None,
        )

        pipeline_smoke: Optional[List[PipelineStep]] = None
        if req.include_pipeline_smoke:
            pipeline_smoke = await _run_pipeline_smoke(
                client, OWL_PIPELINE, "beta-smoke", {}
            )

    healthy = sum(1 for s in stack_status if s.healthy)
    pc = _compute_pyra_confidence(healthy, len(stack_status), pipeline_smoke)

    verdict = "PASS" if pc.gate in ("PASS", "OPTIMAL") else "FAIL"

    report_id = str(uuid.uuid4())
    report = BetaTestReport(
        report_id=report_id,
        agent=AGENT_ID,
        scope=req.scope,
        timestamp=time.time(),
        stack_status=stack_status,
        pipeline_smoke=pipeline_smoke,
        pyra_confidence=pc,
        verdict=verdict,
        seal=_seal({
            "report_id": report_id,
            "scope": req.scope,
            "verdict": verdict,
            "C": pc.C,
        }),
    )
    beta_reports.append(report.model_dump())
    return report

# ── /api/pyraneo/status ───────────────────────────────────────────────────────

@app.get("/api/pyraneo/status")
async def pyraneo_status():
    """Concise status: agent identity, uptime, execution stats, and pyraConfidence hint."""
    return {
        "agent": AGENT_ID,
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "executions_logged": len(execution_log),
        "beta_reports_logged": len(beta_reports),
        "p101_stack_size": len(P101_STACK),
        "owl_pipeline": OWL_PIPELINE,
        "phi_target": PHI_TARGET,
        "kappa": KAPPA,
        "c_crit": C_CRIT,
        "c_opt": C_OPT,
        "patent": PATENT,
        "orcid": ORCID,
    }

# ── /api/pyraneo/pipeline ─────────────────────────────────────────────────────

@app.get("/api/pyraneo/pipeline")
async def get_pipeline():
    """Return the canonical owl-brain-mapped execution pipeline and full service registry."""
    return {
        "owl_pipeline": OWL_PIPELINE,
        "p101_stack": P101_STACK,
        "agent": AGENT_ID,
    }

# ── Entrypoint ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
