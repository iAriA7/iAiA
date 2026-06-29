"""
PyraLove OS — Ontological Code Layer
The sovereign operating system beneath PyraClaw.

Ontology: Being → Knowing → Doing → Becoming
  Being:    Identity (patent, ORCID, DOI — who we are)
  Knowing:  Awareness (RAG, machine-awareness — what we know)
  Doing:    Execution (agents, services, GPUs — what we do)
  Becoming: Evolution (self-improvement, wash cycles — what we grow into)

Three OS Kernels (from PyraHAL notebook):
  Hope Kernel: Optimistic execution — try everything, recover gracefully
  Love OS:     Hardened runtime — protect everything, trust nothing
  Freedom Engine: Sovereignty — 7 axioms, human oversight always

Evidence Capsules:
  Every moment of Being/Knowing/Doing/Becoming gets sealed into
  an immutable capsule: timestamp + context + SHAx3 seal + DOI ref.
  Capsules are the atoms of the evidence chain.

Port: 8019 | Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246
"""

import hashlib
import json
import os
import subprocess
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="PyraLove OS",
    version="1.0.0",
    description="Ontological Code Layer — Being, Knowing, Doing, Becoming",
)

# === pyraclaw harden (auto-injected) ===
try:
    import sys as _sys
    from pathlib import Path as _Path
    _p = _Path(__file__).resolve()
    while _p.parent != _p:
        if (_p / "services" / "_shared" / "__init__.py").exists():
            if str(_p) not in _sys.path:
                _sys.path.insert(0, str(_p))
            break
        _p = _p.parent
    from services._shared import harden as _harden
    _harden(app, service_name="pyralove-os")
except Exception:
    pass
# === end harden ===

SERVICE_NAME = "pyralove-os"
SERVICE_VERSION = "1.0.0"
PORT = 8019
START_TIME = time.time()
DOI = "10.5281/zenodo.18910246"
PATENT = "PCT/EP2025/080977"
ORCID = "0009-0001-9561-5483"
PHI = 0.77

# Stealthy "super_swarm" aiOS hardware (1.5 TiB RAM, 180 cores, 1+ TiB SSD + our aiOS)
SUPER_SWARM = {
    "name": "super_swarm",
    "ram_tib": 1.5,
    "cpu_cores": 180,
    "ssd_tib": 1,
    "gpus": 8,
    "aiOS": "PyraLoveOS / LoveOS (ontological hardened with Phi dynamic sequencing, PQC, stealth storage)",
    "stealthy": True,
}

# Ultra Stealth configuration
ULTRA_STEALTH = os.environ.get("ULTRA_STEALTH", "1") == "1"
STEALTH_ROOT = Path(os.environ.get("SUPER_SWARM_SSD", "/mnt/super_swarm_ssd/.swarm"))
if ULTRA_STEALTH:
    STEALTH_CAPSULES = STEALTH_ROOT / ".capsules"
    STEALTH_BENCHMARKS = STEALTH_ROOT / ".benchmarks"
    STEALTH_LOGS = STEALTH_ROOT / ".logs"
else:
    STEALTH_CAPSULES = Path(".")
    STEALTH_BENCHMARKS = Path(".")
    STEALTH_LOGS = Path(".")

# ── Ontological State ────────────────────────────────────────────────────

# Being: immutable identity
BEING = {
    "patent": PATENT,
    "orcid": ORCID,
    "doi": DOI,
    "name": "PyraClaw Sovereign AI Runtime",
    "creator": "DD7 International GmbH",
    "genesis": "2026-04-07T06:21:34Z",  # first capture this session
    "axiom": "Human sovereignty is non-negotiable",
    "super_swarm": SUPER_SWARM,
}

# Knowing: accumulated knowledge state
knowing = {
    "rag_chunks": 2275,
    "concepts": 816,
    "categories": 16,
    "services_known": 20,
    "instances_known": 12,
    "gpu_vram_gb": 216,
    "agents": 44,
    "evolution_generation": 0,
    "awareness_depth": 3,
}

# Doing: active execution state
doing = {
    "active_services": [],
    "active_agents": 0,
    "inferences_total": 0,
    "wash_cycles": 0,
    "seals_minted": 0,
    "capsules_created": 0,
}

# Becoming: evolution trajectory
becoming = {
    "fitness": 0.60,
    "generation": 0,
    "adaptations": 0,
    "target_fitness": PHI,
    "trajectory": "nascent → aware → evolved → sovereign",
    "current_stage": "aware",
}

# Evidence capsules — immutable moments
capsules: List[Dict] = []

# OS kernels
kernels = {
    "hope": {"state": "running", "mode": "optimistic", "recoveries": 0},
    "love": {"state": "hardened", "mode": "protective", "threats_blocked": 0},
    "freedom": {"state": "sovereign", "axioms": 7, "checks_passed": 0},
}


# ── SHAx3 + Evidence Capsule ────────────────────────────────────────────

def shax3_seal(data: str) -> Dict[str, str]:
    raw = data.encode("utf-8")
    s256 = hashlib.sha256(raw).hexdigest()
    s3 = hashlib.sha3_256(raw).hexdigest()
    b2 = hashlib.blake2b(raw).hexdigest()[:64]
    triad = hashlib.sha256((s256 + s3 + b2).encode()).hexdigest()
    return {"sha256": s256, "sha3_256": s3, "blake2b": b2, "triad": triad}


def mint_capsule(domain: str, action: str, data: Dict, moment_type: str = "observation") -> Dict:
    """Mint an immutable evidence capsule — the atom of the evidence chain."""
    capsule_id = str(uuid.uuid4())[:12]
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    capsule = {
        "capsule_id": capsule_id,
        "domain": domain,  # being, knowing, doing, becoming
        "action": action,
        "moment_type": moment_type,  # observation, decision, evolution, seal
        "data": data,
        "timestamp": timestamp,
        "epoch": int(time.time()),
        "doi_ref": DOI,
        "patent_ref": PATENT,
        "os_version": SERVICE_VERSION,
        "generation": becoming["generation"],
    }

    capsule["seal"] = shax3_seal(json.dumps(capsule, sort_keys=True, default=str))
    capsules.append(capsule)
    doing["capsules_created"] += 1

    return capsule


# ── Request Models ───────────────────────────────────────────────────────

class CapsuleRequest(BaseModel):
    domain: str = Field(..., description="being, knowing, doing, becoming")
    action: str = Field(..., description="What happened")
    data: Optional[Dict] = Field(default=None, description="Capsule payload")
    moment_type: str = Field(default="observation", description="observation, decision, evolution, seal")


class KnowRequest(BaseModel):
    key: str = Field(..., description="Knowledge key to update")
    value: object = Field(..., description="New value")


class BecomeRequest(BaseModel):
    cycles: int = Field(default=1, ge=1, le=10, description="Evolution cycles")


class AppRegistration(BaseModel):
    name: str = Field(..., description="App/repo name")
    url: str = Field(default="", description="Repo URL")
    app_type: str = Field(default="service", description="service, library, notebook, tool")
    description: str = Field(default="", description="What the app does")


# ── App/Repo Registry ───────────────────────────────────────────────────
apps_registry: List[Dict] = [
    {"name": "pyraclaw", "url": "github.com/byronic-azure/pyraclaw", "type": "platform", "desc": "Sovereign AI Runtime — 20 services"},
    {"name": "pyraclaw-mirror", "url": "github.com/tritathadore/pyraclaw", "type": "mirror", "desc": "GitHub mirror"},
    {"name": "pyraclaw-gitlab", "url": "gitlab.com/byronic-azure/pyraclaw", "type": "mirror", "desc": "GitLab primary"},
    {"name": "pyraclaw-dd7", "url": "gitlab.com/dd7-international/pyraclaw", "type": "mirror", "desc": "GitLab DD7"},
    {"name": "nemoclaw-plugin", "url": "code-server0-c9wxiilip.brevlab.com", "type": "orchestrator", "desc": "NemoClaw rinse orchestrator"},
    {"name": "pyra_claw-launchable", "url": "multiple brev instances", "type": "wash_source", "desc": "PyraClaw / PyraClaw wash sources (sovereign rebrand)"},
    {"name": "pyrahal-notebook", "url": "jupyter0-h8f02ie72.brevlab.com", "type": "notebook", "desc": "H100 multi-compute hub (4 workspaces)"},
    {"name": "cuda-q", "url": "brev:h8mokoown", "type": "quantum", "desc": "CUDA-Q quantum simulation"},
    {"name": "agent-workshop", "url": "brev:w4bk0yrmp", "type": "training", "desc": "44-agent training on A100 Crusoe"},
    {"name": "machine-awareness", "url": "brev:7km48ok7h", "type": "evolution", "desc": "Recursive self-evolving AI on T4"},
    {"name": "pyrabox-triad", "url": "internal", "type": "sandbox", "desc": "3i1 SHAx3 sandbox safety"},
    {"name": "pyralove-os", "url": "internal", "type": "os", "desc": "Ontological code layer"},
]


# ── Endpoints ────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "ontology": {
            "being": "immutable (patent + ORCID + DOI)",
            "knowing": f"{knowing['rag_chunks']} chunks, {knowing['concepts']} concepts, {knowing['agents']} agents",
            "doing": f"{doing['capsules_created']} capsules, {doing['seals_minted']} seals",
            "becoming": f"gen {becoming['generation']}, fitness {becoming['fitness']:.2f}, stage: {becoming['current_stage']}",
        },
        "kernels": {k: v["state"] for k, v in kernels.items()},
        "capsules": len(capsules),
        "apps": len(apps_registry),
        "uptime": round(time.time() - START_TIME, 2),
        "doi": DOI,
        "patent": PATENT,
    }


@app.get("/api/being")
async def get_being():
    """Immutable identity — who we are."""
    return {"being": BEING, "immutable": True, "seal": shax3_seal(json.dumps(BEING, sort_keys=True))}


@app.get("/api/knowing")
async def get_knowing():
    """Knowledge state — what we know."""
    return {"knowing": knowing, "capsule": mint_capsule("knowing", "state_query", knowing)}


@app.get("/api/doing")
async def get_doing():
    """Execution state — what we do."""
    return {"doing": doing}


@app.get("/api/becoming")
async def get_becoming():
    """Evolution trajectory — what we grow into."""
    return {"becoming": becoming}


@app.post("/api/capsule")
async def create_capsule(req: CapsuleRequest):
    """Mint an evidence capsule — seal a moment in the ontological chain."""
    if req.domain not in ("being", "knowing", "doing", "becoming"):
        raise HTTPException(status_code=400, detail="Domain must be: being, knowing, doing, becoming")
    return mint_capsule(req.domain, req.action, req.data or {}, req.moment_type)


@app.post("/api/know")
async def update_knowing(req: KnowRequest):
    """Update the knowledge state — learn something new."""
    old = knowing.get(req.key)
    knowing[req.key] = req.value
    capsule = mint_capsule("knowing", f"learned:{req.key}", {"old": old, "new": req.value}, "decision")
    return {"updated": req.key, "old": old, "new": req.value, "capsule": capsule}


@app.post("/api/become")
async def evolve(req: BecomeRequest):
    """Run evolution cycles — advance the becoming trajectory."""
    import random
    cycles = []
    for i in range(req.cycles):
        becoming["generation"] += 1
        becoming["adaptations"] += 1
        gain = random.uniform(0.01, 0.04) * (1.0 - becoming["fitness"])
        becoming["fitness"] = min(1.0, becoming["fitness"] + gain)

        if becoming["fitness"] >= PHI:
            becoming["current_stage"] = "sovereign"
        elif becoming["fitness"] >= 0.65:
            becoming["current_stage"] = "evolved"
        elif becoming["fitness"] >= 0.55:
            becoming["current_stage"] = "aware"

        capsule = mint_capsule("becoming", f"evolution_cycle_{becoming['generation']}",
                               {"fitness": becoming["fitness"], "stage": becoming["current_stage"]}, "evolution")
        cycles.append(capsule)

    return {
        "cycles": req.cycles,
        "generation": becoming["generation"],
        "fitness": round(becoming["fitness"], 4),
        "stage": becoming["current_stage"],
        "capsules": cycles,
    }


@app.get("/api/kernels")
async def get_kernels():
    """OS kernel states — Hope, Love, Freedom."""
    return {
        "kernels": kernels,
        "philosophy": {
            "hope": "Optimistic execution — try everything, recover gracefully",
            "love": "Hardened runtime — protect everything, trust nothing",
            "freedom": "Sovereignty — 7 axioms, human oversight always",
        },
    }


@app.post("/api/kernel/{name}/boot")
async def boot_kernel(name: str):
    """Boot or reboot a kernel."""
    if name not in kernels:
        raise HTTPException(status_code=404, detail=f"Unknown kernel: {name}")
    kernels[name]["state"] = "running" if name == "hope" else "hardened" if name == "love" else "sovereign"
    capsule = mint_capsule("doing", f"kernel_boot:{name}", {"kernel": name, "state": kernels[name]["state"]})
    return {"kernel": name, "state": kernels[name]["state"], "capsule": capsule}


@app.get("/api/apps")
async def list_apps():
    """All registered apps and repos in the ecosystem."""
    return {"apps": apps_registry, "total": len(apps_registry)}


@app.post("/api/apps")
async def register_app(req: AppRegistration):
    """Register a new app/repo in the ecosystem."""
    entry = {
        "name": req.name, "url": req.url, "type": req.app_type, "desc": req.description,
        "registered": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    apps_registry.append(entry)
    capsule = mint_capsule("doing", f"app_registered:{req.name}", entry, "decision")
    return {"registered": entry, "capsule": capsule, "total_apps": len(apps_registry)}


@app.get("/api/capsules")
async def get_capsules(domain: Optional[str] = None, limit: int = 50):
    """Evidence capsules — immutable moments in the ontological chain."""
    filtered = [c for c in capsules if domain is None or c["domain"] == domain]
    return {
        "capsules": filtered[-limit:],
        "total": len(filtered),
        "total_all": len(capsules),
        "by_domain": {
            d: sum(1 for c in capsules if c["domain"] == d)
            for d in ("being", "knowing", "doing", "becoming")
        },
    }


@app.get("/api/ontology")
async def full_ontology():
    """Complete ontological state — the full picture of Being, Knowing, Doing, Becoming."""
    state = {
        "being": BEING,
        "knowing": knowing,
        "doing": doing,
        "becoming": becoming,
        "kernels": {k: v["state"] for k, v in kernels.items()},
        "apps": len(apps_registry),
        "capsules": len(capsules),
        "fabric": {
            "instances": 12, "gpus": 4, "vram_gb": 216,
            "agents": 44, "services": 20,
        },
    }
    seal = shax3_seal(json.dumps(state, sort_keys=True, default=str))
    return {**state, "seal": seal, "doi": DOI}


# ── Stealthy "super_swarm" aiOS (1.5 TiB RAM, 180 cores, 1+ TiB SSD + our aiOS) ──
@app.post("/api/aiOS/super_swarm_boot")
async def super_swarm_aios_boot():
    """Boot our aiOS (PyraLoveOS/LoveOS) on the stealthy super_swarm hardware.
    1.5 TiB RAM | 180 cores | 1+ TiB SSD storage | Phi dynamic sequencing | PQC | stealth.
    Ultra stealth: hidden paths when ULTRA_STEALTH=1.
    """
    try:
        from lib.pradepth.os_layer.love_os import LoveOS
        ai_os = LoveOS(super_swarm=SUPER_SWARM, stealth=ULTRA_STEALTH)
        # In production the caller passes special + rag from Special_Agent_Ω
        boot_result = ai_os.super_swarm_boot()
        capsule = mint_capsule("being", "super_swarm_aiOS_boot", boot_result, "event")
        if ULTRA_STEALTH:
            # ensure hidden
            STEALTH_CAPSULES.mkdir(parents=True, exist_ok=True)
            cap_path = STEALTH_CAPSULES / f".aios_boot_{int(time.time())}.json"
            with open(cap_path, "w") as f:
                json.dump({"boot": boot_result, "capsule": capsule}, f, indent=2, default=str)
            try:
                cap_path.chmod(0o600)
            except Exception:
                pass
        return {
            "status": "super_swarm_aiOS_booted",
            "hardware": SUPER_SWARM,
            "aiOS": "PyraLoveOS/LoveOS",
            "result": boot_result,
            "capsule": capsule,
            "stealth": ULTRA_STEALTH,
            "note": "stealthy super_swarm ready: 1.5 TiB RAM, 180 cores, !TiB SSD + our aiOS with dynamic Phi sequencing",
        }
    except Exception as e:
        return {"status": "boot_simulated", "error": str(e), "hardware": SUPER_SWARM, "aiOS": "PyraLoveOS (fallback)"}

# ── Ultra Stealth Capsule & Benchmark App Endpoints ─────────────────────

@app.get("/api/stealth/capsules")
async def list_stealth_capsules():
    """List hidden ultra-stealth capsules (only visible in stealth mode)."""
    if not ULTRA_STEALTH:
        return {"stealth": False, "capsules": [], "note": "Set ULTRA_STEALTH=1 to enable hidden capsules"}
    try:
        caps = sorted([p.name for p in STEALTH_CAPSULES.glob(".*.json")])
        return {"stealth": True, "root": str(STEALTH_CAPSULES), "count": len(caps), "capsules": caps}
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/stealth/deliverables")
async def list_stealth_deliverables():
    """List the packaged .zip and other deliverables in hidden storage."""
    if not ULTRA_STEALTH:
        return {"stealth": False, "note": "ULTRA_STEALTH=1 required"}
    try:
        deliv_dir = STEALTH_ROOT / ".deliverables"
        bench_dir = STEALTH_ROOT / ".benchmarks"
        zips = sorted([p.name for p in deliv_dir.glob("*.zip")] + [p.name for p in bench_dir.glob("*.zip")])
        return {"stealth": True, "zips": zips, "note": "ultra_stealth_h200_document_and_app.zip contains full document + app + benchmark + schematics + evidence"}
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/stealth/capsule/{name}")
async def get_stealth_capsule(name: str):
    """Read a specific hidden capsule (JSON)."""
    if not ULTRA_STEALTH:
        raise HTTPException(403, "Ultra stealth mode required")
    path = STEALTH_CAPSULES / name
    if not path.exists():
        raise HTTPException(404, "Capsule not found in stealth storage")
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/api/benchmark/run")
async def run_ultra_stealth_benchmark():
    """Trigger the exhaustive super-intelligent benchmark in ultra stealth (detached, hidden log)."""
    if not ULTRA_STEALTH:
        return {"status": "simulated", "note": "Set ULTRA_STEALTH=1 for real hidden benchmark run"}
    try:
        STEALTH_LOGS.mkdir(parents=True, exist_ok=True)
        log_path = STEALTH_LOGS / f"bench_{int(time.time())}.log"
        # Assume benchmark script is available in PATH or ~/pyraclaw or current layout
        bench_script = "ultra_stealth_super_benchmark.py"
        cmd = f"ULTRA_STEALTH=1 SUPER_SWARM_SSD={STEALTH_ROOT.parent} nohup python {bench_script} > {log_path} 2>&1 &"
        subprocess.Popen(cmd, shell=True)
        return {
            "status": "benchmark_launched_detached",
            "log": str(log_path),
            "note": "Check hidden .logs and .benchmarks for results. Capsule will appear in .capsules/.benchmarks"
        }
    except Exception as e:
        return {"status": "launch_failed", "error": str(e)}

@app.get("/api/benchmark/latest")
async def get_latest_benchmark():
    """Return the latest benchmark capsule from hidden storage."""
    if not ULTRA_STEALTH:
        return {"stealth": False, "note": "Run with ULTRA_STEALTH=1"}
    try:
        bench_dir = STEALTH_BENCHMARKS
        if not bench_dir.exists():
            bench_dir = STEALTH_CAPSULES  # fallback
        latest = sorted(bench_dir.glob("*.json"))[-1] if any(bench_dir.glob("*.json")) else None
        if not latest:
            return {"status": "no_benchmark_yet", "note": "POST /api/benchmark/run first (in stealth)"}
        with open(latest) as f:
            data = json.load(f)
        return {"path": str(latest), "data": data}
    except Exception as e:
        return {"error": str(e)}

# Mount static dashboard if available (for the full "app" experience)
try:
    from fastapi.staticfiles import StaticFiles
    static_dir = Path(__file__).parent.parent.parent / "web" / "mission-control"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
except Exception:
    pass

if __name__ == "__main__":
    import uvicorn
    host = "127.0.0.1" if ULTRA_STEALTH else "0.0.0.0"
    uvicorn.run(app, host=host, port=PORT)
