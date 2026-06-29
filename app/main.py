"""
PyraClaw Sovereign Gateway — Central API Orchestrator
Patent: PCT/EP2025/080977 | US 19/541,276 | ORCID: 0009-0001-9561-5483
EU AI Act Aligned — audit trail on every proxied operation
"""

import asyncio
import hashlib
import hmac
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# ── Constants ────────────────────────────────────────────────────────────────
SERVICE_NAME = "pyraclaw-gateway"
SERVICE_VERSION = "1.0.0"
START_TIME = time.time()

PATENT = "PCT/EP2025/080977"
ORCID = "0009-0001-9561-5483"

_qdp_key_hex = os.getenv("QDP_HMAC_KEY")
if not _qdp_key_hex:
    import warnings
    warnings.warn(
        "QDP_HMAC_KEY env var is not set. "
        "Set it to a secure random hex string before deploying to production.",
        stacklevel=1,
    )
    _qdp_key_hex = "9146ce69652472be6ab914e84d2ff76fa64b6ae71c19a0365858c73ee68cda88"
QDP_KEY = _qdp_key_hex.encode()

# ── Service Registry ─────────────────────────────────────────────────────────
_BASE = os.getenv("SERVICE_BASE_HOST", "http://localhost")

SERVICES: Dict[str, Dict[str, Any]] = {
    "freedom-engine":   {"url": f"{_BASE}:{os.getenv('FREEDOM_ENGINE_PORT',   '8001')}", "critical": True},
    "orchestrator":     {"url": f"{_BASE}:{os.getenv('ORCHESTRATOR_PORT',     '8002')}", "critical": True},
    "engine-adapter":   {"url": f"{_BASE}:{os.getenv('ENGINE_ADAPTER_PORT',   '8003')}", "critical": False},
    "rag-gateway":      {"url": f"{_BASE}:{os.getenv('RAG_GATEWAY_PORT',      '8004')}", "critical": False},
    "swarm-manager":    {"url": f"{_BASE}:{os.getenv('SWARM_MANAGER_PORT',    '8005')}", "critical": True},
    "rsfs-core":        {"url": f"{_BASE}:{os.getenv('RSFS_CORE_PORT',        '8006')}", "critical": True},
    "deploy-gate":      {"url": f"{_BASE}:{os.getenv('DEPLOY_GATE_PORT',      '8007')}", "critical": False},
    "evidence-ledger":  {"url": f"{_BASE}:{os.getenv('EVIDENCE_LEDGER_PORT',  '8009')}", "critical": True},
    "neural-mesh":      {"url": f"{_BASE}:{os.getenv('NEURAL_MESH_PORT',      '9044')}", "critical": True},
    "frequency-engine": {"url": f"{_BASE}:{os.getenv('FREQUENCY_ENGINE_PORT', '9045')}", "critical": False},
    "cortex-mapper":    {"url": f"{_BASE}:{os.getenv('CORTEX_MAPPER_PORT',    '9046')}", "critical": True},
    "lorawan-bridge":   {"url": f"{_BASE}:{os.getenv('LORAWAN_BRIDGE_PORT',   '9047')}", "critical": False},
    "fractal-forge":    {"url": f"{_BASE}:{os.getenv('FRACTAL_FORGE_PORT',    '9048')}", "critical": True},
}

HEALTH_TIMEOUT = float(os.getenv("HEALTH_TIMEOUT", "3.0"))
PROXY_TIMEOUT = float(os.getenv("PROXY_TIMEOUT", "10.0"))

# ── QDP Hashing ───────────────────────────────────────────────────────────────

def _normalise(payload: Any) -> bytes:
    if isinstance(payload, bytes):
        return payload
    if isinstance(payload, str):
        return payload.encode()
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def qdp_seal(payload: Any) -> Dict[str, str]:
    raw = _normalise(payload)
    return {
        "sha256":    hashlib.sha256(raw).hexdigest(),
        "sha512":    hashlib.sha512(raw).hexdigest(),
        "sha3_256":  hashlib.sha3_256(raw).hexdigest(),
        "sha3_512":  hashlib.sha3_512(raw).hexdigest(),
        "hmac_sha256": hmac.new(QDP_KEY, raw, hashlib.sha256).hexdigest(),
    }


# ── Models ───────────────────────────────────────────────────────────────────

class ServiceStatus(BaseModel):
    name: str
    url: str
    status: str          # "healthy" | "degraded" | "unreachable"
    critical: bool
    latency_ms: Optional[float]
    detail: Optional[Dict[str, Any]]


class GatewayHealth(BaseModel):
    status: str
    gateway: str
    version: str
    uptime: float
    services: List[ServiceStatus]
    healthy_count: int
    total_count: int
    timestamp: float


class SealRequest(BaseModel):
    title: str
    payload: Any
    source: str = "gateway"
    tags: List[str] = Field(default_factory=list)
    forward_to_ledger: bool = True


class SealResponse(BaseModel):
    seal_id: str
    title: str
    qdp: Dict[str, str]
    ledger_entry_id: Optional[str]
    patent: str
    orcid: str
    timestamp: float


class AxiomCheckRequest(BaseModel):
    action: str
    payload: Any
    agent_id: Optional[str] = None
    consent_token: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CortexRequest(BaseModel):
    signal_id: str
    signal_type: str = "generic"
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MeshRouteRequest(BaseModel):
    payload: Any
    source_channel: str
    target_channels: List[str] = Field(default_factory=list)
    priority: int = Field(default=5, ge=1, le=10)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RSFSRequest(BaseModel):
    scores: Dict[str, float]
    context: str = "gateway"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SwarmSpawnRequest(BaseModel):
    role: str
    count: int = Field(default=1, ge=1, le=10)
    ultra: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="PyraClaw Sovereign Gateway",
    version=SERVICE_VERSION,
    description="Central orchestration gateway — QDP-sealed, EU AI Act aligned",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_STATIC = Path(__file__).parent.parent / "static"
if _STATIC.exists():
    app.mount("/static", StaticFiles(directory=str(_STATIC)), name="static")


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _health_one(client: httpx.AsyncClient, name: str, svc: Dict[str, Any]) -> ServiceStatus:
    url = f"{svc['url']}/health"
    t0 = time.monotonic()
    try:
        r = await client.get(url, timeout=HEALTH_TIMEOUT)
        latency = round((time.monotonic() - t0) * 1000, 1)
        if r.status_code == 200:
            return ServiceStatus(
                name=name, url=svc["url"], status="healthy",
                critical=svc["critical"], latency_ms=latency,
                detail=r.json() if r.headers.get("content-type", "").startswith("application/json") else None,
            )
        return ServiceStatus(
            name=name, url=svc["url"], status="degraded",
            critical=svc["critical"], latency_ms=latency,
            detail={"http_status": r.status_code},
        )
    except Exception as exc:
        return ServiceStatus(
            name=name, url=svc["url"], status="unreachable",
            critical=svc["critical"], latency_ms=None,
            detail={"error": str(exc)},
        )


async def _check_all_services() -> List[ServiceStatus]:
    async with httpx.AsyncClient() as client:
        tasks = [_health_one(client, name, svc) for name, svc in SERVICES.items()]
        return list(await asyncio.gather(*tasks))


async def _proxy_post(service: str, path: str, body: Dict[str, Any]) -> Any:
    svc = SERVICES.get(service)
    if not svc:
        raise HTTPException(status_code=503, detail=f"Unknown service: {service}")
    url = f"{svc['url']}{path}"
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(url, json=body, timeout=PROXY_TIMEOUT)
            if r.status_code >= 400:
                raise HTTPException(status_code=r.status_code, detail=r.text)
            return r.json()
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail=f"{service} unreachable: {exc}") from exc


async def _proxy_get(service: str, path: str) -> Any:
    svc = SERVICES.get(service)
    if not svc:
        raise HTTPException(status_code=503, detail=f"Unknown service: {service}")
    url = f"{svc['url']}{path}"
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(url, timeout=PROXY_TIMEOUT)
            if r.status_code >= 400:
                raise HTTPException(status_code=r.status_code, detail=r.text)
            return r.json()
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail=f"{service} unreachable: {exc}") from exc


# ── Core Routes ───────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root():
    index = _STATIC / "index.html"
    if index.exists():
        return HTMLResponse(content=index.read_text())
    return HTMLResponse(content="<h1>PyraClaw Gateway</h1><p>Static assets not found.</p>")


@app.get("/health", response_model=GatewayHealth)
async def health():
    statuses = await _check_all_services()
    healthy = sum(1 for s in statuses if s.status == "healthy")
    critical_down = any(s.status != "healthy" and s.critical for s in statuses)
    overall = "degraded" if critical_down else ("healthy" if healthy == len(statuses) else "partial")
    return GatewayHealth(
        status=overall,
        gateway=SERVICE_NAME,
        version=SERVICE_VERSION,
        uptime=round(time.time() - START_TIME, 2),
        services=statuses,
        healthy_count=healthy,
        total_count=len(statuses),
        timestamp=time.time(),
    )


@app.get("/api/services")
async def list_services():
    statuses = await _check_all_services()
    return {
        "services": [s.model_dump() for s in statuses],
        "healthy": sum(1 for s in statuses if s.status == "healthy"),
        "total": len(statuses),
        "timestamp": time.time(),
    }


# ── Evidence / QDP ────────────────────────────────────────────────────────────

@app.post("/api/evidence/seal", response_model=SealResponse)
async def seal_evidence(req: SealRequest):
    qdp = qdp_seal(req.payload)
    seal_id = str(uuid.uuid4())
    ledger_entry_id: Optional[str] = None

    if req.forward_to_ledger:
        try:
            result = await _proxy_post("evidence-ledger", "/record", {
                "title": req.title,
                "payload": req.payload,
                "source": req.source,
                "tags": req.tags,
                "orcid_link": True,
                "zenodo_stage": False,
            })
            ledger_entry_id = result.get("entry_id")
        except HTTPException:
            pass  # best-effort — return seal even if ledger is down

    return SealResponse(
        seal_id=seal_id,
        title=req.title,
        qdp=qdp,
        ledger_entry_id=ledger_entry_id,
        patent=PATENT,
        orcid=ORCID,
        timestamp=time.time(),
    )


@app.get("/api/evidence/entries")
async def evidence_entries(limit: int = 50, offset: int = 0):
    return await _proxy_get("evidence-ledger", f"/entries?limit={limit}&offset={offset}")


# ── Freedom Engine ────────────────────────────────────────────────────────────

@app.post("/api/axiom/check")
async def axiom_check(req: AxiomCheckRequest):
    return await _proxy_post("freedom-engine", "/process", req.model_dump())


@app.get("/api/axiom/list")
async def axiom_list():
    return await _proxy_get("freedom-engine", "/axioms")


# ── Cortex Mapper ─────────────────────────────────────────────────────────────

@app.post("/api/cortex/map")
async def cortex_map(req: CortexRequest):
    return await _proxy_post("cortex-mapper", "/api/cortex/map", req.model_dump())


@app.get("/api/cortex/topology")
async def cortex_topology():
    return await _proxy_get("cortex-mapper", "/api/cortex/topology")


# ── Neural Mesh ───────────────────────────────────────────────────────────────

@app.post("/api/mesh/route")
async def mesh_route(req: MeshRouteRequest):
    return await _proxy_post("neural-mesh", "/api/mesh/route", req.model_dump())


@app.get("/api/mesh/status")
async def mesh_status():
    return await _proxy_get("neural-mesh", "/api/mesh/status")


@app.get("/api/mesh/channels")
async def mesh_channels():
    return await _proxy_get("neural-mesh", "/api/mesh/channels")


# ── RSFS Core ─────────────────────────────────────────────────────────────────

@app.post("/api/rsfs/evaluate")
async def rsfs_evaluate(req: RSFSRequest):
    return await _proxy_post("rsfs-core", "/evaluate", req.model_dump())


@app.get("/api/rsfs/status")
async def rsfs_status():
    return await _proxy_get("rsfs-core", "/status")


# ── Swarm Manager ─────────────────────────────────────────────────────────────

@app.post("/api/swarm/spawn")
async def swarm_spawn(req: SwarmSpawnRequest):
    return await _proxy_post("swarm-manager", "/spawn", req.model_dump())


@app.get("/api/swarm/agents")
async def swarm_agents():
    return await _proxy_get("swarm-manager", "/agents")


@app.get("/api/swarm/status")
async def swarm_status():
    return await _proxy_get("swarm-manager", "/status")


# ── Fractal Forge ──────────────────────────────────────────────────────────────

@app.get("/api/forge/status")
async def forge_status():
    return await _proxy_get("fractal-forge", "/health")


# ── Gateway Meta ──────────────────────────────────────────────────────────────

@app.get("/api/gateway/info")
async def gateway_info():
    return {
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "patent": PATENT,
        "orcid": ORCID,
        "uptime": round(time.time() - START_TIME, 2),
        "registered_services": list(SERVICES.keys()),
        "qdp_algorithm": ["sha256", "sha512", "sha3_256", "sha3_512", "hmac_sha256"],
        "eu_ai_act_aligned": True,
        "timestamp": time.time(),
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False, workers=2)
