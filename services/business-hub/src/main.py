"""
Business Hub Service — PyraClaw High-Level Business Orchestration
Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

Provides:
  - Business workflow templates (B2B onboarding, compliance audit, sales)
  - KPI tracking and performance dashboard
  - B2B partnership pipeline (prospect → engaged → contracted)
  - ROI and commercial metric tracking
  - Customer lifecycle management
  - Agent-driven business task dispatch

DD7 International GmbH | MINTED_GREEN | SURGICAL
"""

import hashlib
import json
import time
import uuid
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# ── Constants ────────────────────────────────────────────────────────────────
SERVICE_NAME    = "business-hub"
SERVICE_VERSION = "1.0.0"
PORT            = 8011
START_TIME      = time.time()

# ── Workflow Templates ───────────────────────────────────────────────────────
WORKFLOW_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "b2b_onboarding": {
        "id": "b2b_onboarding",
        "name": "B2B Partner Onboarding",
        "description": "Full onboarding pipeline for a new enterprise partner",
        "phases": [
            {"phase": 1, "name": "Discovery",     "tasks": ["Needs assessment", "Use-case mapping", "Technical fit review"]},
            {"phase": 2, "name": "Qualification", "tasks": ["Budget confirmation", "Authority check", "Timeline alignment"]},
            {"phase": 3, "name": "Proposal",      "tasks": ["SOW drafting", "Pricing model", "Legal review", "NDA execution"]},
            {"phase": 4, "name": "Pilot",         "tasks": ["Environment setup", "Data ingestion", "KPI baseline measurement"]},
            {"phase": 5, "name": "Contract",      "tasks": ["MSA execution", "SLA finalization", "Evidence trail QDP sealed"]},
            {"phase": 6, "name": "Go-Live",       "tasks": ["Production deployment", "Handover to CSM", "30-day check-in"]},
        ],
        "estimated_days": 45,
        "owner_role": "sales",
    },
    "compliance_audit": {
        "id": "compliance_audit",
        "name": "EU AI Act Compliance Audit",
        "description": "Structured audit to verify EU AI Act alignment across all services",
        "phases": [
            {"phase": 1, "name": "Scoping",         "tasks": ["Risk classification", "Service inventory", "Data flow mapping"]},
            {"phase": 2, "name": "Evidence Gather",  "tasks": ["QDP log export", "RSFS scorecard", "Incident log review"]},
            {"phase": 3, "name": "Gap Analysis",     "tasks": ["7-axiom check", "Human oversight review", "Transparency audit"]},
            {"phase": 4, "name": "Remediation",      "tasks": ["Fix identified gaps", "Retest", "Document changes"]},
            {"phase": 5, "name": "Certification",    "tasks": ["Final RSFS gate", "Sign-off", "QDP-sealed audit report"]},
        ],
        "estimated_days": 14,
        "owner_role": "compliance",
    },
    "sales_pipeline": {
        "id": "sales_pipeline",
        "name": "Enterprise Sales Pipeline",
        "description": "Structured enterprise sales process from prospect to closed deal",
        "phases": [
            {"phase": 1, "name": "Prospecting",     "tasks": ["ICP identification", "Market research", "Outreach drafting"]},
            {"phase": 2, "name": "First Contact",   "tasks": ["Cold outreach", "Warm introduction", "Event attendance"]},
            {"phase": 3, "name": "Discovery Call",  "tasks": ["Pain point mapping", "Budget range", "Decision timeline"]},
            {"phase": 4, "name": "Demo & Proof",    "tasks": ["Live demo", "Proof of concept", "ROI modelling"]},
            {"phase": 5, "name": "Negotiation",     "tasks": ["Pricing agreement", "Terms negotiation", "Legal review"]},
            {"phase": 6, "name": "Close",           "tasks": ["Contract signature", "Kickoff scheduling", "CRM update"]},
        ],
        "estimated_days": 90,
        "owner_role": "sales",
    },
    "product_launch": {
        "id": "product_launch",
        "name": "Product Launch Workflow",
        "description": "Structured launch process for a new PyraClaw module or feature",
        "phases": [
            {"phase": 1, "name": "Readiness",    "tasks": ["Feature freeze", "RSFS gate PASS", "Security review"]},
            {"phase": 2, "name": "Staging",      "tasks": ["Canary deploy", "Integration tests", "Performance baseline"]},
            {"phase": 3, "name": "Comms",        "tasks": ["Release notes", "Customer notifications", "Partner briefing"]},
            {"phase": 4, "name": "Production",   "tasks": ["Full deploy via Deploy Gate", "Rollback plan confirmed"]},
            {"phase": 5, "name": "Post-Launch",  "tasks": ["30-day monitoring", "Feedback collection", "Retrospective"]},
        ],
        "estimated_days": 7,
        "owner_role": "engineering",
    },
}

# ── B2B Partnership Pipeline ─────────────────────────────────────────────────
# Tier 1 companies from business development docs
PROSPECT_POOL: List[Dict[str, Any]] = [
    {"company": "Siemens",             "tier": 1, "fit": "Industrial digitalization, OT/IT convergence"},
    {"company": "Schneider Electric",  "tier": 1, "fit": "Infrastructure software, secure orchestration"},
    {"company": "ABB",                 "tier": 1, "fit": "Industrial automation, evidence-first AI"},
    {"company": "Thales",              "tier": 1, "fit": "Defence, aerospace, regulated AI systems"},
    {"company": "Leonardo",            "tier": 1, "fit": "Defence electronics, sovereign AI infrastructure"},
    {"company": "SAP",                 "tier": 2, "fit": "ERP AI layer, EU compliance, regulated enterprise"},
    {"company": "Bosch",               "tier": 2, "fit": "IoT + AI, industrial edge, LoRaWAN integration"},
    {"company": "Airbus",              "tier": 2, "fit": "Aerospace AI, safety-critical evidence systems"},
    {"company": "Deutsche Telekom",    "tier": 2, "fit": "Telecom AI, network intelligence, EU sovereignty"},
    {"company": "Volkswagen Group",    "tier": 3, "fit": "Automotive AI, regulatory compliance, EV data"},
]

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
workflows:    Dict[str, Dict[str, Any]] = {}   # workflow_id -> instance
kpis:         Dict[str, Dict[str, Any]] = {}   # kpi_id     -> KPI record
pipeline:     Dict[str, Dict[str, Any]] = {}   # prospect   -> pipeline entry

# Pre-populate pipeline with prospect pool
for _p in PROSPECT_POOL:
    _key = _p["company"].lower().replace(" ", "_")
    pipeline[_key] = {
        "pipeline_id": f"pip-{uuid.uuid4().hex[:8]}",
        "company": _p["company"],
        "tier": _p["tier"],
        "fit": _p["fit"],
        "stage": "prospect",
        "created_at": time.time(),
        "updated_at": time.time(),
        "notes": [],
        "owner": None,
    }

# ── Pydantic Models ──────────────────────────────────────────────────────────

class WorkflowLaunchRequest(BaseModel):
    template_id: str
    name: str
    owner: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class WorkflowPhaseUpdate(BaseModel):
    workflow_id: str
    phase: int
    status: str = Field(description="pending | in_progress | done | blocked")
    notes: Optional[str] = None

class KPICreateRequest(BaseModel):
    name: str
    description: str
    target: float
    unit: str
    category: str = Field(default="operational")

class KPIUpdateRequest(BaseModel):
    kpi_id: str
    value: float
    source: Optional[str] = None

class PipelineUpdateRequest(BaseModel):
    company_key: str
    stage: str = Field(description="prospect | engaged | proposal | pilot | contracted | closed_won | closed_lost")
    owner: Optional[str] = None
    notes: Optional[str] = None

class ROIRequest(BaseModel):
    investment_eur: float
    revenue_eur: float
    cost_savings_eur: float = 0.0
    time_period_months: int = 12

# ── FastAPI App ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="PyraClaw Business Hub",
    version=SERVICE_VERSION,
    description="High-Level Business Orchestration — MINTED_GREEN | SURGICAL",
)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "workflows": len(workflows),
        "kpis": len(kpis),
        "pipeline_entries": len(pipeline),
    }


# ── Workflow Template Endpoints ──────────────────────────────────────────────

@app.get("/api/templates")
async def list_templates():
    return {
        "total": len(WORKFLOW_TEMPLATES),
        "templates": [
            {
                "id": t["id"],
                "name": t["name"],
                "description": t["description"],
                "phases": len(t["phases"]),
                "estimated_days": t["estimated_days"],
                "owner_role": t["owner_role"],
            }
            for t in WORKFLOW_TEMPLATES.values()
        ],
    }


@app.get("/api/templates/{template_id}")
async def get_template(template_id: str):
    tmpl = WORKFLOW_TEMPLATES.get(template_id)
    if not tmpl:
        raise HTTPException(status_code=404, detail=f"Template {template_id} not found")
    return tmpl


@app.post("/api/workflows/launch")
async def launch_workflow(req: WorkflowLaunchRequest):
    tmpl = WORKFLOW_TEMPLATES.get(req.template_id)
    if not tmpl:
        raise HTTPException(status_code=404, detail=f"Template {req.template_id} not found")

    workflow_id = f"wf-{uuid.uuid4().hex[:10]}"
    phases = [
        {
            **ph,
            "status": "pending",
            "started_at": None,
            "completed_at": None,
            "notes": None,
        }
        for ph in tmpl["phases"]
    ]
    record: Dict[str, Any] = {
        "workflow_id": workflow_id,
        "template_id": req.template_id,
        "name": req.name,
        "owner": req.owner,
        "status": "active",
        "phases": phases,
        "created_at": time.time(),
        "updated_at": time.time(),
        "metadata": req.metadata,
    }
    record["seal"] = qdp_seal(record)
    workflows[workflow_id] = record
    return {"workflow_id": workflow_id, "name": req.name, "phases": len(phases), "seal": record["seal"]}


@app.post("/api/workflows/phase-update")
async def update_phase(req: WorkflowPhaseUpdate):
    wf = workflows.get(req.workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow {req.workflow_id} not found")

    phase_entry = next((p for p in wf["phases"] if p["phase"] == req.phase), None)
    if not phase_entry:
        raise HTTPException(status_code=404, detail=f"Phase {req.phase} not found in workflow")

    phase_entry["status"] = req.status
    phase_entry["notes"] = req.notes
    if req.status == "in_progress" and not phase_entry["started_at"]:
        phase_entry["started_at"] = time.time()
    if req.status == "done":
        phase_entry["completed_at"] = time.time()

    all_done = all(p["status"] == "done" for p in wf["phases"])
    wf["status"] = "completed" if all_done else "active"
    wf["updated_at"] = time.time()
    wf["seal"] = qdp_seal(wf)
    return {"workflow_id": req.workflow_id, "phase": req.phase, "status": req.status, "seal": wf["seal"]}


@app.get("/api/workflows")
async def list_workflows(status: Optional[str] = None):
    result = list(workflows.values())
    if status:
        result = [w for w in result if w["status"] == status]
    return [
        {"workflow_id": w["workflow_id"], "name": w["name"], "status": w["status"],
         "template_id": w["template_id"], "owner": w["owner"], "created_at": w["created_at"]}
        for w in result
    ]


@app.get("/api/workflows/{workflow_id}")
async def get_workflow(workflow_id: str):
    wf = workflows.get(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    return wf


# ── KPI Endpoints ────────────────────────────────────────────────────────────

@app.post("/api/kpis/create")
async def create_kpi(req: KPICreateRequest):
    kpi_id = f"kpi-{uuid.uuid4().hex[:8]}"
    record: Dict[str, Any] = {
        "kpi_id": kpi_id,
        "name": req.name,
        "description": req.description,
        "target": req.target,
        "current_value": 0.0,
        "unit": req.unit,
        "category": req.category,
        "history": [],
        "status": "below_target",
        "created_at": time.time(),
        "updated_at": time.time(),
    }
    kpis[kpi_id] = record
    return {"kpi_id": kpi_id, "name": req.name}


@app.post("/api/kpis/update")
async def update_kpi(req: KPIUpdateRequest):
    kpi = kpis.get(req.kpi_id)
    if not kpi:
        raise HTTPException(status_code=404, detail=f"KPI {req.kpi_id} not found")
    kpi["history"].append({
        "value": req.value,
        "source": req.source,
        "recorded_at": time.time(),
    })
    kpi["current_value"] = req.value
    kpi["status"] = "on_target" if req.value >= kpi["target"] else "below_target"
    kpi["updated_at"] = time.time()
    return {"kpi_id": req.kpi_id, "value": req.value, "status": kpi["status"]}


@app.get("/api/kpis")
async def list_kpis(category: Optional[str] = None):
    result = list(kpis.values())
    if category:
        result = [k for k in result if k["category"] == category]
    return [
        {"kpi_id": k["kpi_id"], "name": k["name"], "current_value": k["current_value"],
         "target": k["target"], "unit": k["unit"], "status": k["status"]}
        for k in result
    ]


# ── Pipeline Endpoints ───────────────────────────────────────────────────────

@app.get("/api/pipeline")
async def get_pipeline(stage: Optional[str] = None, tier: Optional[int] = None):
    result = list(pipeline.values())
    if stage:
        result = [p for p in result if p["stage"] == stage]
    if tier:
        result = [p for p in result if p["tier"] == tier]
    return {
        "total": len(result),
        "entries": [
            {"pipeline_id": p["pipeline_id"], "company": p["company"],
             "tier": p["tier"], "stage": p["stage"], "owner": p["owner"]}
            for p in result
        ],
    }


@app.post("/api/pipeline/update")
async def update_pipeline(req: PipelineUpdateRequest):
    entry = pipeline.get(req.company_key)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Pipeline entry '{req.company_key}' not found")
    entry["stage"] = req.stage
    if req.owner:
        entry["owner"] = req.owner
    if req.notes:
        entry["notes"].append({"note": req.notes, "at": time.time()})
    entry["updated_at"] = time.time()
    seal = qdp_seal(entry)
    return {"pipeline_id": entry["pipeline_id"], "company": entry["company"],
            "stage": req.stage, "seal": seal}


@app.post("/api/pipeline/add")
async def add_pipeline_entry(company: str, tier: int = 3, fit: str = "", owner: Optional[str] = None):
    key = company.lower().replace(" ", "_")
    if key in pipeline:
        raise HTTPException(status_code=409, detail=f"Company '{company}' already in pipeline")
    entry: Dict[str, Any] = {
        "pipeline_id": f"pip-{uuid.uuid4().hex[:8]}",
        "company": company,
        "tier": tier,
        "fit": fit,
        "stage": "prospect",
        "created_at": time.time(),
        "updated_at": time.time(),
        "notes": [],
        "owner": owner,
    }
    pipeline[key] = entry
    return {"pipeline_id": entry["pipeline_id"], "company": company, "stage": "prospect"}


# ── ROI Calculator ───────────────────────────────────────────────────────────

@app.post("/api/roi/calculate")
async def calculate_roi(req: ROIRequest):
    net_benefit = req.revenue_eur + req.cost_savings_eur - req.investment_eur
    roi_pct = round((net_benefit / req.investment_eur) * 100, 2) if req.investment_eur > 0 else 0.0
    annualised_roi = round(roi_pct * (12 / req.time_period_months), 2) if req.time_period_months > 0 else 0.0
    payback_months = round(req.investment_eur / ((req.revenue_eur + req.cost_savings_eur) / req.time_period_months), 1) \
        if (req.revenue_eur + req.cost_savings_eur) > 0 else None

    result = {
        "investment_eur": req.investment_eur,
        "revenue_eur": req.revenue_eur,
        "cost_savings_eur": req.cost_savings_eur,
        "net_benefit_eur": round(net_benefit, 2),
        "roi_pct": roi_pct,
        "annualised_roi_pct": annualised_roi,
        "payback_months": payback_months,
        "time_period_months": req.time_period_months,
        "seal": qdp_seal({"investment": req.investment_eur, "net_benefit": net_benefit}),
    }
    return result


# ── Dashboard ────────────────────────────────────────────────────────────────

@app.get("/api/dashboard")
async def dashboard():
    kpi_list = list(kpis.values())
    on_target = sum(1 for k in kpi_list if k["status"] == "on_target")
    pipeline_list = list(pipeline.values())
    stage_counts: Dict[str, int] = {}
    for p in pipeline_list:
        stage_counts[p["stage"]] = stage_counts.get(p["stage"], 0) + 1

    workflow_list = list(workflows.values())

    return {
        "service": SERVICE_NAME,
        "timestamp": time.time(),
        "kpis": {
            "total": len(kpis),
            "on_target": on_target,
            "below_target": len(kpis) - on_target,
        },
        "pipeline": {
            "total_prospects": len(pipeline),
            "by_stage": stage_counts,
            "tier_1": sum(1 for p in pipeline_list if p["tier"] == 1),
            "tier_2": sum(1 for p in pipeline_list if p["tier"] == 2),
            "tier_3": sum(1 for p in pipeline_list if p["tier"] == 3),
        },
        "workflows": {
            "total": len(workflow_list),
            "active": sum(1 for w in workflow_list if w["status"] == "active"),
            "completed": sum(1 for w in workflow_list if w["status"] == "completed"),
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
