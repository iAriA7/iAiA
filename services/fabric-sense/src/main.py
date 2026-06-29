"""
Fabric Sense — Hardware introspection for the PyraClaw fabric.
Reports actual GPUs (via nvidia-smi), CPU, RAM, disk, and Brev metadata.
Picks the right GPU for a given VRAM requirement.

Every report is QDP-sealed for audit per CLAUDE.md.

DD7 International GmbH | Patent: PCT/EP2025/080977
ORCID: 0009-0001-9561-5483
"""

import hashlib
import json
import os
import shutil
import subprocess
import time
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

SERVICE_NAME = "fabric-sense"
SERVICE_VERSION = "1.0.0"
PORT = 8044
START_TIME = time.time()


# ── QDP 4-Layer Seal ────────────────────────────────────────────────────────
def qdp_seal(payload: str) -> Dict[str, str]:
    b = payload.encode("utf-8")
    return {
        "qdp_version": "1.0.0",
        "sha256":   hashlib.sha256(b).hexdigest(),
        "sha512":   hashlib.sha512(b).hexdigest(),
        "sha3_256": hashlib.sha3_256(b).hexdigest(),
        "sha3_512": hashlib.sha3_512(b).hexdigest(),
        "ts_iso":   time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


# ── Probes ──────────────────────────────────────────────────────────────────
def probe_gpus() -> List[Dict[str, Any]]:
    """nvidia-smi if present; empty list otherwise."""
    if not shutil.which("nvidia-smi"):
        return []
    try:
        out = subprocess.check_output(
            ["nvidia-smi",
             "--query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu",
             "--format=csv,noheader,nounits"],
            timeout=4, text=True,
        )
    except Exception as e:
        return [{"error": f"nvidia-smi failed: {e}"}]
    gpus = []
    for line in out.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 7:
            continue
        gpus.append({
            "index":         int(parts[0]),
            "name":          parts[1],
            "vram_total_mb": int(parts[2]),
            "vram_used_mb":  int(parts[3]),
            "vram_free_mb":  int(parts[4]),
            "util_pct":      int(parts[5]),
            "temp_c":        int(parts[6]),
        })
    return gpus


def probe_cpu() -> Dict[str, Any]:
    info: Dict[str, Any] = {"cores_logical": os.cpu_count() or 0}
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    info["model"] = line.split(":", 1)[1].strip()
                    break
    except Exception:
        pass
    try:
        # load average
        info["loadavg_1_5_15"] = list(os.getloadavg())
    except Exception:
        pass
    return info


def probe_ram() -> Dict[str, Any]:
    try:
        out = subprocess.check_output(["free", "-m"], timeout=2, text=True)
        # second line: Mem: total used free shared buff/cache available
        line = out.splitlines()[1].split()
        return {
            "total_mb":     int(line[1]),
            "used_mb":      int(line[2]),
            "free_mb":      int(line[3]),
            "available_mb": int(line[6]) if len(line) >= 7 else None,
        }
    except Exception as e:
        return {"error": str(e)}


def probe_disk() -> Dict[str, Any]:
    try:
        usage = shutil.disk_usage("/")
        return {
            "total_gb": round(usage.total / 1024**3, 2),
            "used_gb":  round(usage.used  / 1024**3, 2),
            "free_gb":  round(usage.free  / 1024**3, 2),
        }
    except Exception as e:
        return {"error": str(e)}


def probe_brev() -> Dict[str, Any]:
    return {
        "org_id":          os.getenv("BREV_ORG_ID"),
        "compute_env_id":  os.getenv("BREV_COMPUTE_ENV_ID"),
        "code_server_url": os.getenv("BREV_CODE_SERVER_URL"),
        "jupyter_url":     os.getenv("BREV_JUPYTER_URL"),
        "host":            os.uname().nodename,
    }


# ── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(title="PyraClaw Fabric Sense", version=SERVICE_VERSION)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "nvidia_smi": shutil.which("nvidia-smi") is not None,
    }


class FabricReport(BaseModel):
    gpus: List[Dict[str, Any]]
    cpu: Dict[str, Any]
    ram: Dict[str, Any]
    disk: Dict[str, Any]
    brev: Dict[str, Any]
    captured_at: str
    seal: Dict[str, str]


@app.get("/v1/fabric", response_model=FabricReport)
async def fabric():
    payload = {
        "gpus": probe_gpus(),
        "cpu":  probe_cpu(),
        "ram":  probe_ram(),
        "disk": probe_disk(),
        "brev": probe_brev(),
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    payload["seal"] = qdp_seal(json.dumps(payload, sort_keys=True, default=str))
    return payload


class RouteRequest(BaseModel):
    vram_gb:   float = Field(0.0, ge=0.0, description="Required VRAM in GB")
    task:      str   = Field("inference", description="embed | inference | rerank")


@app.post("/v1/fabric/route")
async def fabric_route(req: RouteRequest):
    gpus = probe_gpus()
    if not gpus:
        raise HTTPException(503, "No GPUs detected on this host")

    need_mb = int(req.vram_gb * 1024)
    eligible = [g for g in gpus if g.get("vram_free_mb", 0) >= need_mb]
    if not eligible:
        raise HTTPException(409, f"No GPU with {req.vram_gb} GB free VRAM")

    # Prefer the one with the most free VRAM for big jobs;
    # for small embed jobs, prefer the smallest eligible to leave big GPUs free.
    if req.task == "embed":
        chosen = min(eligible, key=lambda g: g["vram_free_mb"])
    else:
        chosen = max(eligible, key=lambda g: g["vram_free_mb"])

    decision = {
        "task": req.task,
        "vram_gb_requested": req.vram_gb,
        "chosen_gpu": chosen,
        "alternatives": [g for g in eligible if g["index"] != chosen["index"]],
    }
    decision["seal"] = qdp_seal(json.dumps(decision, sort_keys=True))
    return decision


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
