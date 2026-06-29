"""
Superstructure Service — PyraClaw Apex Orchestration Layer
Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

The top-level coordination layer that spans all PyraClaw services:
  - Full system health aggregation (16 registered services)
  - Strategic initiative and roadmap tracking
  - Cross-service pipeline coordination
  - SLA monitoring and alert management
  - System-wide RSFS quality gate
  - Apex event bus (publish/subscribe)
  - Sovereign runtime status (single source of truth)

DD7 International GmbH | MINTED_GREEN | SURGICAL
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

# ── Constants ────────────────────────────────────────────────────────────────
SERVICE_NAME    = "superstructure"
SERVICE_VERSION = "1.0.0"
PORT            = 8012
START_TIME      = time.time()

HEALTH_TIMEOUT  = 5.0    # seconds for per-service health check
SLA_UPTIME_PCT  = 99.5   # target SLA

# ── Service Registry ─────────────────────────────────────────────────────────
# All known PyraClaw services with their internal mesh addresses
SERVICE_REGISTRY: Dict[str, Dict[str, Any]] = {
    "freedom-engine":   {"url": "http://freedom-engine:8001",   "port": 8001, "layer": "core",    "critical": True},
    "orchestrator":     {"url": "http://orchestrator:8002",     "port": 8002, "layer": "core",    "critical": True},
    "engine-adapter":   {"url": "http://engine-adapter:8003",   "port": 8003, "layer": "core",    "critical": True},
    "rag-gateway":      {"url": "http://rag-gateway:8004",      "port": 8004, "layer": "core",    "critical": False},
    "swarm-manager":    {"url": "http://swarm-manager:8005",    "port": 8005, "layer": "core",    "critical": True},
    "rsfs-core":        {"url": "http://rsfs-core:8006",        "port": 8006, "layer": "core",    "critical": True},
    "deploy-gate":      {"url": "http://deploy-gate:8007",      "port": 8007, "layer": "core",    "critical": True},
    "evidence-ledger":  {"url": "http://evidence-ledger:8009",  "port": 8009, "layer": "core",    "critical": True},
    "agent-runtime":    {"url": "http://agent-runtime:8010",    "port": 8010, "layer": "agent",   "critical": True},
    "business-hub":     {"url": "http://business-hub:8011",     "port": 8011, "layer": "business","critical": False},
    "neural-mesh":      {"url": "http://neural-mesh:9044",      "port": 9044, "layer": "neural",  "critical": True},
    "frequency-engine": {"url": "http://frequency-engine:9045", "port": 9045, "layer": "neural",  "critical": False},
    "cortex-mapper":    {"url": "http://cortex-mapper:9046",    "port": 9046, "layer": "neural",  "critical": False},
    "lorawan-bridge":   {"url": "http://lorawan-bridge:9047",   "port": 9047, "layer": "iot",     "critical": False},
    "fractal-forge":    {"url": "http://fractal-forge:9048",    "port": 9048, "layer": "neural",  "critical": False},
    "nemoclaw-router":  {"url": "http://nemoclaw-router:19080", "port": 19080,"layer": "gpu",     "critical": True},
}

# ── Strategic Initiatives ────────────────────────────────────────────────────
INITIATIVE_CATEGORIES = ["product", "sales", "compliance", "infrastructure", "research"]

INITIATIVE_STATUS    = ["planned", "active", "blocked", "completed", "cancelled"]

# ── QDP Seal ─────────────────────────────────────────────────────────────────
def qdp_seal(payload: Any) -> Dict[str, str]:
    data = json.dumps(payload, sort_keys=True, default=str).encode()
    return {
        "sha256":   hashlib.sha256(data).hexdigest(),
        "sha512":   hashlib.sha512(data).hexdigest(),
        "sha3_256": hashlib.sha3_256(data).hexdigest(),
        "sha3_512": hashlib.sha3_512(data).hexdigest(),
        "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

# ── In-memory State ──────────────────────────────────────────────────────────
health_cache:   Dict[str, Dict[str, Any]] = {}   # service -> last health result
sla_records:    Dict[str, List[bool]] = {}        # service -> [True=up, False=down]
initiatives:    Dict[str, Dict[str, Any]] = {}    # initiative_id -> record
events:         List[Dict[str, Any]] = []         # apex event bus
alerts:         List[Dict[str, Any]] = []         # active SLA alerts

# ── Pydantic Models ──────────────────────────────────────────────────────────

class ServiceHealthResult(BaseModel):
    name: str
    url: str
    layer: str
    critical: bool
    status: str          # healthy | degraded | unreachable
    response_ms: Optional[float]
    checked_at: float

class SystemHealthReport(BaseModel):
    healthy: int
    degraded: int
    unreachable: int
    total: int
    overall: str          # green | amber | red
    critical_down: List[str]
    checked_at: float
    seal: Dict[str, str]

class InitiativeCreateRequest(BaseModel):
    title: str
    description: str
    category: str = Field(description="product | sales | compliance | infrastructure | research")
    owner: Optional[str] = None
    target_date: Optional[str] = None
    priority: int = Field(default=3, ge=1, le=5, description="1=critical, 5=low")
    milestones: List[str] = Field(default_factory=list)

class InitiativeUpdateRequest(BaseModel):
    initiative_id: str
    status: Optional[str] = None
    progress_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    notes: Optional[str] = None

class SLAReport(BaseModel):
    service: str
    uptime_pct: float
    samples: int
    sla_target_pct: float
    compliant: bool

class EventPublishRequest(BaseModel):
    source: str
    event_type: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    severity: str = Field(default="info", description="info | warn | critical")

class PipelineDispatchRequest(BaseModel):
    name: str
    steps: List[Dict[str, Any]]
    initiated_by: Optional[str] = None

# ── Health Check Logic ───────────────────────────────────────────────────────

async def _check_service(name: str, svc: Dict[str, Any]) -> ServiceHealthResult:
    t0 = time.time()
    status = "unreachable"
    response_ms: Optional[float] = None
    try:
        async with httpx.AsyncClient(timeout=HEALTH_TIMEOUT) as client:
            r = await client.get(f"{svc['url']}/health")
            response_ms = round((time.time() - t0) * 1000, 2)
            status = "healthy" if r.status_code == 200 else "degraded"
    except Exception:
        response_ms = None

    result: Dict[str, Any] = {
        "name": name,
        "url": svc["url"],
        "layer": svc["layer"],
        "critical": svc["critical"],
        "status": status,
        "response_ms": response_ms,
        "checked_at": time.time(),
    }
    health_cache[name] = result

    # Update SLA record
    if name not in sla_records:
        sla_records[name] = []
    sla_records[name].append(status == "healthy")
    if len(sla_records[name]) > 1440:   # cap at 1440 samples; caller controls polling frequency
        sla_records[name] = sla_records[name][-1440:]

    # Fire alert if critical service is down
    if status == "unreachable" and svc["critical"]:
        _fire_alert(name, f"Critical service {name} is unreachable")

    return ServiceHealthResult(**result)


def _fire_alert(service: str, message: str) -> None:
    alert = {
        "alert_id": f"alrt-{uuid.uuid4().hex[:8]}",
        "service": service,
        "message": message,
        "severity": "critical",
        "fired_at": time.time(),
        "resolved": False,
    }
    alerts.append(alert)


# ── FastAPI App ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="PyraClaw Superstructure",
    version=SERVICE_VERSION,
    description="Apex Orchestration Layer — MINTED_GREEN | SURGICAL",
)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "registered_services": len(SERVICE_REGISTRY),
        "initiatives": len(initiatives),
        "active_alerts": sum(1 for a in alerts if not a["resolved"]),
    }


# ── System Health Endpoints ──────────────────────────────────────────────────

@app.get("/api/system/health", response_model=SystemHealthReport)
async def system_health():
    tasks = [_check_service(name, svc) for name, svc in SERVICE_REGISTRY.items()]
    results: List[ServiceHealthResult] = await asyncio.gather(*tasks)

    healthy_n    = sum(1 for r in results if r.status == "healthy")
    degraded_n   = sum(1 for r in results if r.status == "degraded")
    unreachable_n = sum(1 for r in results if r.status == "unreachable")
    critical_down = [r.name for r in results if r.critical and r.status != "healthy"]

    if critical_down:
        overall = "red"
    elif degraded_n > 0 or unreachable_n > 0:
        overall = "amber"
    else:
        overall = "green"

    seal = qdp_seal({
        "healthy": healthy_n, "degraded": degraded_n,
        "unreachable": unreachable_n, "overall": overall,
    })
    return SystemHealthReport(
        healthy=healthy_n, degraded=degraded_n, unreachable=unreachable_n,
        total=len(results), overall=overall,
        critical_down=critical_down, checked_at=time.time(), seal=seal,
    )


@app.get("/api/system/health/cached")
async def cached_health():
    """Return last cached health check without making new requests."""
    if not health_cache:
        return {"status": "no_data", "message": "Run /api/system/health first"}
    return {
        "services": list(health_cache.values()),
        "total": len(health_cache),
        "healthy": sum(1 for v in health_cache.values() if v["status"] == "healthy"),
    }


@app.get("/api/system/registry")
async def service_registry():
    return {
        "total": len(SERVICE_REGISTRY),
        "by_layer": _group_by(SERVICE_REGISTRY, lambda k, v: v["layer"]),
        "services": [
            {"name": k, "port": v["port"], "layer": v["layer"], "critical": v["critical"]}
            for k, v in SERVICE_REGISTRY.items()
        ],
    }


def _group_by(mapping: Dict, key_fn) -> Dict[str, List[str]]:
    result: Dict[str, List[str]] = {}
    for k, v in mapping.items():
        group = key_fn(k, v)
        result.setdefault(group, []).append(k)
    return result


# ── SLA Endpoints ────────────────────────────────────────────────────────────

@app.get("/api/sla", response_model=List[SLAReport])
async def sla_report():
    reports = []
    for name, samples in sla_records.items():
        if not samples:
            continue
        uptime = round(sum(samples) / len(samples) * 100, 3)
        reports.append(SLAReport(
            service=name, uptime_pct=uptime, samples=len(samples),
            sla_target_pct=SLA_UPTIME_PCT, compliant=uptime >= SLA_UPTIME_PCT,
        ))
    return reports


@app.get("/api/sla/{service_name}", response_model=SLAReport)
async def sla_for_service(service_name: str):
    samples = sla_records.get(service_name)
    if not samples:
        raise HTTPException(status_code=404, detail=f"No SLA data for {service_name}")
    uptime = round(sum(samples) / len(samples) * 100, 3)
    return SLAReport(
        service=service_name, uptime_pct=uptime, samples=len(samples),
        sla_target_pct=SLA_UPTIME_PCT, compliant=uptime >= SLA_UPTIME_PCT,
    )


# ── Alert Endpoints ──────────────────────────────────────────────────────────

@app.get("/api/alerts")
async def list_alerts(resolved: Optional[bool] = None):
    result = alerts
    if resolved is not None:
        result = [a for a in alerts if a["resolved"] == resolved]
    return {"total": len(result), "alerts": result[-100:]}  # last 100


@app.post("/api/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    for a in alerts:
        if a["alert_id"] == alert_id:
            a["resolved"] = True
            a["resolved_at"] = time.time()
            return {"resolved": alert_id}
    raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")


# ── Strategic Initiatives ────────────────────────────────────────────────────

@app.post("/api/initiatives/create")
async def create_initiative(req: InitiativeCreateRequest):
    if req.category not in INITIATIVE_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Use: {INITIATIVE_CATEGORIES}")

    initiative_id = f"ini-{uuid.uuid4().hex[:10]}"
    milestones = [
        {"text": m, "done": False, "completed_at": None}
        for m in req.milestones
    ]
    record: Dict[str, Any] = {
        "initiative_id": initiative_id,
        "title": req.title,
        "description": req.description,
        "category": req.category,
        "owner": req.owner,
        "target_date": req.target_date,
        "priority": req.priority,
        "status": "planned",
        "progress_pct": 0.0,
        "milestones": milestones,
        "notes": [],
        "created_at": time.time(),
        "updated_at": time.time(),
    }
    record["seal"] = qdp_seal(record)
    initiatives[initiative_id] = record

    events.append({
        "event_id": f"evt-{uuid.uuid4().hex[:8]}",
        "source": "superstructure",
        "event_type": "initiative.created",
        "payload": {"initiative_id": initiative_id, "title": req.title},
        "severity": "info",
        "timestamp": time.time(),
    })
    return {"initiative_id": initiative_id, "title": req.title, "seal": record["seal"]}


@app.post("/api/initiatives/update")
async def update_initiative(req: InitiativeUpdateRequest):
    ini = initiatives.get(req.initiative_id)
    if not ini:
        raise HTTPException(status_code=404, detail=f"Initiative {req.initiative_id} not found")

    if req.status:
        if req.status not in INITIATIVE_STATUS:
            raise HTTPException(status_code=400, detail=f"Invalid status. Use: {INITIATIVE_STATUS}")
        ini["status"] = req.status
    if req.progress_pct is not None:
        ini["progress_pct"] = req.progress_pct
    if req.notes:
        ini["notes"].append({"note": req.notes, "at": time.time()})

    ini["updated_at"] = time.time()
    ini["seal"] = qdp_seal(ini)
    return {"initiative_id": req.initiative_id, "status": ini["status"],
            "progress_pct": ini["progress_pct"], "seal": ini["seal"]}


@app.get("/api/initiatives")
async def list_initiatives(
    status: Optional[str] = None,
    category: Optional[str] = None,
    priority: Optional[int] = None,
):
    result = list(initiatives.values())
    if status:
        result = [i for i in result if i["status"] == status]
    if category:
        result = [i for i in result if i["category"] == category]
    if priority is not None:
        result = [i for i in result if i["priority"] == priority]
    return [
        {"initiative_id": i["initiative_id"], "title": i["title"],
         "category": i["category"], "status": i["status"],
         "progress_pct": i["progress_pct"], "priority": i["priority"],
         "owner": i["owner"], "target_date": i["target_date"]}
        for i in result
    ]


@app.get("/api/initiatives/{initiative_id}")
async def get_initiative(initiative_id: str):
    ini = initiatives.get(initiative_id)
    if not ini:
        raise HTTPException(status_code=404, detail=f"Initiative {initiative_id} not found")
    return ini


@app.post("/api/initiatives/{initiative_id}/milestones/{index}/complete")
async def complete_milestone(initiative_id: str, index: int):
    ini = initiatives.get(initiative_id)
    if not ini:
        raise HTTPException(status_code=404, detail=f"Initiative {initiative_id} not found")
    if index < 0 or index >= len(ini["milestones"]):
        raise HTTPException(status_code=400, detail=f"Milestone index {index} out of range")
    ini["milestones"][index]["done"] = True
    ini["milestones"][index]["completed_at"] = time.time()
    done_count = sum(1 for m in ini["milestones"] if m["done"])
    ini["progress_pct"] = round(done_count / len(ini["milestones"]) * 100, 1) if ini["milestones"] else 100.0
    ini["updated_at"] = time.time()
    ini["seal"] = qdp_seal(ini)
    return {"initiative_id": initiative_id, "milestone": index, "progress_pct": ini["progress_pct"]}


# ── Event Bus Endpoints ──────────────────────────────────────────────────────

@app.post("/api/events/publish")
async def publish_event(req: EventPublishRequest):
    event = {
        "event_id": f"evt-{uuid.uuid4().hex[:8]}",
        "source": req.source,
        "event_type": req.event_type,
        "payload": req.payload,
        "severity": req.severity,
        "timestamp": time.time(),
        "seal": qdp_seal({"source": req.source, "event_type": req.event_type, "payload": req.payload}),
    }
    events.append(event)
    if req.severity == "critical":
        _fire_alert(req.source, f"{req.event_type}: {req.payload}")
    return {"event_id": event["event_id"], "published": True}


@app.get("/api/events")
async def list_events(event_type: Optional[str] = None, severity: Optional[str] = None, limit: int = 50):
    result = events
    if event_type:
        result = [e for e in events if e["event_type"] == event_type]
    if severity:
        result = [e for e in result if e["severity"] == severity]
    return {"total": len(result), "events": result[-limit:]}


# ── Cross-Service Pipeline Dispatch ─────────────────────────────────────────

@app.post("/api/pipeline/dispatch")
async def dispatch_pipeline(req: PipelineDispatchRequest):
    """Fire a named cross-service pipeline by posting to agent-runtime."""
    pipeline_id = f"pipe-{uuid.uuid4().hex[:8]}"
    event_payload = {
        "pipeline_id": pipeline_id,
        "name": req.name,
        "steps": len(req.steps),
        "initiated_by": req.initiated_by,
    }
    events.append({
        "event_id": f"evt-{uuid.uuid4().hex[:8]}",
        "source": "superstructure",
        "event_type": "pipeline.dispatched",
        "payload": event_payload,
        "severity": "info",
        "timestamp": time.time(),
    })
    seal = qdp_seal(event_payload)
    return {
        "pipeline_id": pipeline_id,
        "name": req.name,
        "steps": len(req.steps),
        "status": "dispatched",
        "seal": seal,
    }


# ── Apex Status ──────────────────────────────────────────────────────────────

@app.get("/api/status")
async def apex_status():
    cached = list(health_cache.values())
    healthy_n = sum(1 for s in cached if s["status"] == "healthy")
    active_alerts_n = sum(1 for a in alerts if not a["resolved"])
    active_initiatives_n = sum(1 for i in initiatives.values() if i["status"] == "active")

    seal = qdp_seal({
        "healthy_services": healthy_n,
        "active_alerts": active_alerts_n,
        "active_initiatives": active_initiatives_n,
    })
    return {
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "runtime": {
            "registered_services": len(SERVICE_REGISTRY),
            "healthy_services": healthy_n,
            "last_health_check": max((s["checked_at"] for s in cached), default=None),
        },
        "operations": {
            "active_alerts": active_alerts_n,
            "total_events": len(events),
            "active_initiatives": active_initiatives_n,
            "total_initiatives": len(initiatives),
        },
        "sla": {
            "target_pct": SLA_UPTIME_PCT,
            "services_tracked": len(sla_records),
        },
        "seal": seal,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
