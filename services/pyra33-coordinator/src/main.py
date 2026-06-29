"""
PyRa33 Coordinator — F×T Super-Structure for the Dual Brain
Routes queries across the PYR_33 lattice (3 faces × 3 tiers = 9 facets)
to the existing Owl (cortex-mapper) and RAG (rag-h100) services,
fuses results, and seals every response with QDP 4-layer hashing.

Architecture per DUAL_BRAIN.md and PYR_33.md.

DD7 International GmbH | Patent: PCT/EP2025/080977
ORCID: 0009-0001-9561-5483 | 0009-0003-9584-1741
"""

import hashlib
import json
import os
import time
import uuid
from typing import Any, Dict, List, Literal, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# ── Constants ───────────────────────────────────────────────────────────────
SERVICE_NAME = "pyra33-coordinator"
SERVICE_VERSION = "1.0.0"
PORT = 8033
START_TIME = time.time()

OWL_URL = os.getenv("OWL_BRAIN_ENDPOINT", "http://cortex-mapper:9046")
RAG_URL = os.getenv("RAG_BRAIN_ENDPOINT", "http://rag-h100:8013")
DEFAULT_FUSION = os.getenv("DUAL_BRAIN_FUSION_POLICY", "weighted")
HTTP_TIMEOUT = float(os.getenv("DUAL_BRAIN_TIMEOUT_S", "8.0"))

# Third brain (optional) — enabled when NIM_INFERENCE_URL is set.
NIM_URL = os.getenv("NIM_INFERENCE_URL", "")
NIM_API_KEY = os.getenv("NIM_API_KEY", "")
NIM_MODEL = os.getenv("NIM_MODEL", "nvidia/llama-3.3-nemotron-super-49b-v1")
NIM_ENABLED = bool(NIM_URL)

FusionPolicy = Literal["weighted", "owl_first", "rag_first", "nim_first", "parallel"]

# ── PYR_33 Lattice ──────────────────────────────────────────────────────────
# Face → signal_type for cortex-mapper, default fusion policy per face.
FACE_SPEC: Dict[str, Dict[str, Any]] = {
    "F1": {"name": "Provenance", "owl_signal": "memory",  "default_fusion": "weighted"},
    "F2": {"name": "Performance","owl_signal": "motor",   "default_fusion": "rag_first"},
    "F3": {"name": "Posture",    "owl_signal": "spatial", "default_fusion": "owl_first"},
}
TIER_SPEC: Dict[str, Dict[str, Any]] = {
    "T1": {"name": "Apex",   "intensity": 0.9},
    "T2": {"name": "Mantle", "intensity": 0.6},
    "T3": {"name": "Base",   "intensity": 0.3},
}

def expand_lattice() -> List[Dict[str, Any]]:
    facets = []
    for f, fs in FACE_SPEC.items():
        for t, ts in TIER_SPEC.items():
            facets.append({
                "facet": f"{f}.{t}",
                "face": fs["name"],
                "tier": ts["name"],
                "owl_signal": fs["owl_signal"],
                "owl_intensity": ts["intensity"],
                "default_fusion": fs["default_fusion"],
            })
    return facets

# ── QDP 4-Layer Seal (per CLAUDE.md) ────────────────────────────────────────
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

# ── Schemas ─────────────────────────────────────────────────────────────────
class QueryEnvelope(BaseModel):
    text: str = Field(..., description="Natural-language query")
    facet: str = Field(default="F2.T2", pattern="^F[123]\\.T[123]$")
    fusion_policy: Optional[FusionPolicy] = None
    weights: Dict[str, float] = Field(
        default_factory=lambda: {"owl": 0.34, "rag": 0.33, "nim": 0.33}
    )
    include_nim: bool = Field(default=True, description="Run the NIM brain if configured")
    require_seal: bool = True
    top_k: int = 4

class BrainResult(BaseModel):
    source: str
    ok: bool
    latency_ms: float
    payload: Dict[str, Any]
    error: Optional[str] = None

class CoordinatorResponse(BaseModel):
    query_id: str
    facet: str
    fusion_policy: FusionPolicy
    owl: Optional[BrainResult]
    rag: Optional[BrainResult]
    nim: Optional[BrainResult]
    fused: Dict[str, Any]
    seal: Optional[Dict[str, str]] = None

# ── In-memory seal ledger (for /v1/seal/{id}) ───────────────────────────────
seal_ledger: Dict[str, Dict[str, Any]] = {}

# ── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="PyRa33 Coordinator",
    version=SERVICE_VERSION,
    description="F×T super-structure routing across the dual brain",
)

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "owl_endpoint": OWL_URL,
        "rag_endpoint": RAG_URL,
        "nim_enabled": NIM_ENABLED,
        "nim_model": NIM_MODEL if NIM_ENABLED else None,
        "facets": len(expand_lattice()),
    }

@app.get("/v1/lattice")
async def lattice():
    """Return the full PYR_33 super-structure: 9 facets with their routing."""
    return {
        "faces": FACE_SPEC,
        "tiers": TIER_SPEC,
        "facets": expand_lattice(),
        "doctrine": "PYR_33.md",
    }

# ── Brain calls ─────────────────────────────────────────────────────────────
async def call_owl(text: str, facet: str) -> BrainResult:
    f, _ = facet.split(".")
    spec = FACE_SPEC[f]
    intensity = TIER_SPEC[facet.split(".")[1]]["intensity"]
    body = {
        "signal_id": f"owl-{uuid.uuid4().hex[:12]}",
        "signal_type": spec["owl_signal"],
        "intensity": intensity,
        "metadata": {"facet": facet, "text": text[:512]},
    }
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as c:
            r = await c.post(f"{OWL_URL}/api/cortex/map", json=body)
            r.raise_for_status()
            return BrainResult(
                source="owl",
                ok=True,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                payload=r.json(),
            )
    except Exception as e:
        return BrainResult(
            source="owl", ok=False,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            payload={}, error=str(e),
        )

async def call_rag(text: str, top_k: int) -> BrainResult:
    body = {"query": text, "top_k": top_k, "generate": True, "model": "nim"}
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as c:
            r = await c.post(f"{RAG_URL}/api/query", json=body)
            r.raise_for_status()
            return BrainResult(
                source="rag",
                ok=True,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                payload=r.json(),
            )
    except Exception as e:
        return BrainResult(
            source="rag", ok=False,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            payload={}, error=str(e),
        )


async def call_nim(text: str) -> BrainResult:
    """Third brain — direct NVIDIA NIM chat completion (OpenAI-compatible)."""
    if not NIM_ENABLED:
        return BrainResult(source="nim", ok=False, latency_ms=0.0,
                           payload={}, error="NIM_INFERENCE_URL not configured")
    headers = {"Content-Type": "application/json"}
    if NIM_API_KEY:
        headers["Authorization"] = f"Bearer {NIM_API_KEY}"
    body = {
        "model": NIM_MODEL,
        "messages": [
            {"role": "system",
             "content": "You are the NIM brain in a PyraClaw coordinator. Answer concisely; cite uncertainty."},
            {"role": "user", "content": text},
        ],
        "max_tokens": 1024,
        "temperature": 0.2,
    }
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as c:
            r = await c.post(f"{NIM_URL}/v1/chat/completions",
                             headers=headers, json=body)
            r.raise_for_status()
            data = r.json()
            answer = data["choices"][0]["message"]["content"]
            return BrainResult(
                source="nim",
                ok=True,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                payload={"answer": answer, "model": NIM_MODEL,
                         "usage": data.get("usage", {})},
            )
    except Exception as e:
        return BrainResult(
            source="nim", ok=False,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            payload={}, error=str(e),
        )

# ── Fusion ──────────────────────────────────────────────────────────────────
def _ok(r: Optional[BrainResult]) -> bool:
    return bool(r and r.ok)

def _payload(r: Optional[BrainResult]) -> Optional[Dict[str, Any]]:
    return r.payload if r else None

def fuse(policy: FusionPolicy,
         owl: Optional[BrainResult],
         rag: Optional[BrainResult],
         nim: Optional[BrainResult],
         weights: Dict[str, float]) -> Dict[str, Any]:
    flags = {"owl_ok": _ok(owl), "rag_ok": _ok(rag), "nim_ok": _ok(nim)}

    if policy == "parallel":
        return {"mode": "parallel",
                "owl": _payload(owl), "rag": _payload(rag), "nim": _payload(nim)}

    if policy in ("owl_first", "rag_first", "nim_first"):
        order_map = {
            "owl_first": [(owl, "owl"), (rag, "rag"), (nim, "nim")],
            "rag_first": [(rag, "rag"), (owl, "owl"), (nim, "nim")],
            "nim_first": [(nim, "nim"), (rag, "rag"), (owl, "owl")],
        }
        primary, primary_src = {}, "none"
        for r, src in order_map[policy]:
            if _ok(r):
                primary, primary_src = r.payload, src
                break
        return {"mode": policy, "primary_source": primary_src,
                "primary": primary, **flags}

    # weighted: 3-way blend, normalised across whatever brains responded
    w = {"owl": weights.get("owl", 0.0),
         "rag": weights.get("rag", 0.0),
         "nim": weights.get("nim", 0.0)}
    available = {k: w[k] for k, r in
                 (("owl", owl), ("rag", rag), ("nim", nim)) if _ok(r)}
    total = sum(available.values()) or 1.0
    norm = {k: round(v / total, 4) for k, v in available.items()}
    return {
        "mode": "weighted",
        "weights_normalised": norm,
        "owl": _payload(owl),
        "rag": _payload(rag),
        "nim": _payload(nim),
        **flags,
    }

# ── Query ───────────────────────────────────────────────────────────────────
@app.post("/v1/query", response_model=CoordinatorResponse)
async def query(env: QueryEnvelope):
    f = env.facet.split(".")[0]
    if f not in FACE_SPEC:
        raise HTTPException(400, f"Unknown face in facet: {env.facet}")
    policy: FusionPolicy = env.fusion_policy or FACE_SPEC[f]["default_fusion"]

    owl_res: Optional[BrainResult] = None
    rag_res: Optional[BrainResult] = None
    nim_res: Optional[BrainResult] = None

    use_nim = env.include_nim and NIM_ENABLED

    if policy == "owl_first":
        owl_res = await call_owl(env.text, env.facet)
        if not owl_res.ok:
            rag_res = await call_rag(env.text, env.top_k)
            if use_nim and not rag_res.ok:
                nim_res = await call_nim(env.text)
    elif policy == "rag_first":
        rag_res = await call_rag(env.text, env.top_k)
        if not rag_res.ok:
            owl_res = await call_owl(env.text, env.facet)
            if use_nim and not owl_res.ok:
                nim_res = await call_nim(env.text)
    elif policy == "nim_first":
        if use_nim:
            nim_res = await call_nim(env.text)
        if not (nim_res and nim_res.ok):
            rag_res = await call_rag(env.text, env.top_k)
            if not rag_res.ok:
                owl_res = await call_owl(env.text, env.facet)
    else:  # weighted | parallel — fan out
        owl_res = await call_owl(env.text, env.facet)
        rag_res = await call_rag(env.text, env.top_k)
        if use_nim:
            nim_res = await call_nim(env.text)

    fused = fuse(policy, owl_res, rag_res, nim_res, env.weights)
    qid = f"qry_{uuid.uuid4().hex}"

    seal = None
    if env.require_seal:
        seal = qdp_seal(json.dumps({"qid": qid, "facet": env.facet, "fused": fused},
                                   sort_keys=True))
        seal_ledger[qid] = {"facet": env.facet, "policy": policy, "seal": seal}

    return CoordinatorResponse(
        query_id=qid,
        facet=env.facet,
        fusion_policy=policy,
        owl=owl_res,
        rag=rag_res,
        nim=nim_res,
        fused=fused,
        seal=seal,
    )

@app.get("/v1/seal/{query_id}")
async def get_seal(query_id: str):
    if query_id not in seal_ledger:
        raise HTTPException(404, "Seal not found")
    return seal_ledger[query_id]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
