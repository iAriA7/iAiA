"""Kimi Agent - proxy service for Moonshot/Kimi.

Wraps Moonshot's OpenAI-compatible chat-completions API behind:
  - harden() middleware (auth + rate limit + structured logs + CORS)
  - cost guards: model allowlist, max-tokens cap, body-size cap, timeout

KIMI_API_KEY lives only in this process's env. Callers authenticate with
PyraClaw bearer tokens; they cannot extract the upstream key.

Endpoints:
  GET  /health           — liveness, reports configuration state
  GET  /models           — allowlist of usable Kimi models
  POST /chat             — generic Kimi chat passthrough (allowlisted models)
  POST /capsule-summary  — operator-friendly summary of a capsule manifest
"""
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Optional, List

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SERVICE_NAME = "kimi-agent"
SERVICE_VERSION = "1.0.0"
PORT = int(os.environ.get("PORT", "8012"))
START_TIME = time.time()

KIMI_BASE_URL = os.environ.get("KIMI_BASE_URL", "https://api.moonshot.ai/v1").rstrip("/")
KIMI_API_KEY = os.environ.get("KIMI_API_KEY", "")
KIMI_DEFAULT_MODEL = os.environ.get("KIMI_DEFAULT_MODEL", "moonshot-v1-8k")
KIMI_ALLOWED_MODELS = tuple(
    m.strip() for m in os.environ.get(
        "KIMI_ALLOWED_MODELS",
        "moonshot-v1-8k,moonshot-v1-32k,moonshot-v1-128k,kimi-k2-0711-preview").split(",")
    if m.strip())
KIMI_MAX_TOKENS_CAP = int(os.environ.get("KIMI_MAX_TOKENS_CAP", "1024"))
KIMI_MAX_BODY_BYTES = int(os.environ.get("KIMI_MAX_BODY_KIB", "64")) * 1024
KIMI_TIMEOUT_S = float(os.environ.get("KIMI_TIMEOUT_S", "30"))

app = FastAPI(title="PyraClaw Kimi Agent", version=SERVICE_VERSION,
              description=__doc__)

try:
    from services._shared import harden, log_request
    harden(app, service_name=SERVICE_NAME)
except ImportError:
    def log_request(event):
        sys.stdout.write(json.dumps(event) + "\n"); sys.stdout.flush()


class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(system|user|assistant)$")
    content: str = Field(..., max_length=KIMI_MAX_BODY_BYTES)


class ChatRequest(BaseModel):
    messages: List[ChatMessage] = Field(..., min_length=1, max_length=32)
    model: Optional[str] = None
    max_tokens: Optional[int] = Field(default=None, ge=1)
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)


class CapsuleSummaryRequest(BaseModel):
    capsule: dict = Field(..., description="The capsule manifest dict")
    model: Optional[str] = None
    max_tokens: Optional[int] = Field(default=200, ge=32, le=1024)


def _check_configured():
    if not KIMI_API_KEY:
        raise HTTPException(503,
            "Kimi proxy not configured. Set $KIMI_API_KEY in this service's "
            "environment. The key never leaves the service process.")


def _resolve_model(requested):
    model = requested or KIMI_DEFAULT_MODEL
    if model not in KIMI_ALLOWED_MODELS:
        raise HTTPException(400,
            f"model '{model}' not in allowlist. Allowed: {list(KIMI_ALLOWED_MODELS)}. "
            f"Adjust KIMI_ALLOWED_MODELS env if you need others.")
    return model


def _cap_tokens(requested):
    if requested is None:
        return min(512, KIMI_MAX_TOKENS_CAP)
    return min(requested, KIMI_MAX_TOKENS_CAP)


async def _kimi_chat(messages, model, max_tokens, temperature=None):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens}
    if temperature is not None:
        body["temperature"] = temperature
    serialized = json.dumps(body).encode()
    if len(serialized) > KIMI_MAX_BODY_BYTES:
        raise HTTPException(413,
            f"body {len(serialized)} bytes > KIMI_MAX_BODY_KIB cap")
    started = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=KIMI_TIMEOUT_S) as client:
            r = await client.post(
                f"{KIMI_BASE_URL}/chat/completions",
                content=serialized,
                headers={
                    "Authorization": f"Bearer {KIMI_API_KEY}",
                    "Content-Type": "application/json"})
    except httpx.TimeoutException:
        raise HTTPException(504, f"Kimi upstream timeout after {KIMI_TIMEOUT_S}s")
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Kimi upstream error: {e!r}")
    log_request({
        "service": SERVICE_NAME, "event": "kimi_call",
        "model": model, "status": r.status_code,
        "dur_ms": round((time.monotonic() - started) * 1000, 1),
        "bytes_out": len(serialized)})
    if r.status_code != 200:
        raise HTTPException(r.status_code,
            f"Kimi returned {r.status_code}: {r.text[:500]}")
    return r.json()


@app.get("/health")
def health():
    return {
        "status": "operational",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime_s": round(time.time() - START_TIME, 1),
        "configured": bool(KIMI_API_KEY),
        "base_url": KIMI_BASE_URL,
        "default_model": KIMI_DEFAULT_MODEL,
        "allowed_models": list(KIMI_ALLOWED_MODELS),
        "max_tokens_cap": KIMI_MAX_TOKENS_CAP,
        "max_body_bytes": KIMI_MAX_BODY_BYTES,
        "timeout_s": KIMI_TIMEOUT_S}


@app.get("/models")
def models():
    return {
        "default": KIMI_DEFAULT_MODEL,
        "allowed": list(KIMI_ALLOWED_MODELS),
        "max_tokens_cap": KIMI_MAX_TOKENS_CAP}


@app.post("/chat")
async def chat(req: ChatRequest):
    _check_configured()
    model = _resolve_model(req.model)
    max_tokens = _cap_tokens(req.max_tokens)
    upstream = await _kimi_chat(
        messages=[m.model_dump() for m in req.messages],
        model=model, max_tokens=max_tokens, temperature=req.temperature)
    choice = (upstream.get("choices") or [{}])[0]
    return {
        "model": model,
        "reply": (choice.get("message") or {}).get("content", ""),
        "finish": choice.get("finish_reason"),
        "usage": upstream.get("usage", {})}


CAPSULE_SUMMARY_SYSTEM = (
    "You are an audit assistant for the PyraClaw evidence-capsule pipeline. "
    "You are given a capsule manifest as JSON. Reply with EXACTLY three short "
    "bullet points (one line each, no preamble): "
    "(1) what the capsule represents in plain English, "
    "(2) the notable QDP / fractal / sealing metrics, "
    "(3) any anomaly or concern an operator should review before minting. "
    "If nothing is anomalous in (3), say 'No anomalies detected.' Do not "
    "speculate beyond the data given. Do not invent metrics. Do not claim "
    "the capsule is 'safe' or 'verified' - those are reserved terms.")


@app.post("/capsule-summary")
async def capsule_summary(req: CapsuleSummaryRequest):
    _check_configured()
    model = _resolve_model(req.model)
    max_tokens = _cap_tokens(req.max_tokens)
    capsule_json = json.dumps(req.capsule, sort_keys=True, indent=2)
    if len(capsule_json) > 32 * 1024:
        capsule_json = capsule_json[:32 * 1024] + "\n...(truncated for cost cap)"
    upstream = await _kimi_chat(
        messages=[
            {"role": "system", "content": CAPSULE_SUMMARY_SYSTEM},
            {"role": "user", "content": capsule_json}],
        model=model, max_tokens=max_tokens, temperature=0.2)
    choice = (upstream.get("choices") or [{}])[0]
    return {
        "model": model,
        "summary": (choice.get("message") or {}).get("content", "").strip(),
        "finish": choice.get("finish_reason"),
        "usage": upstream.get("usage", {}),
        "disclaimer": (
            "AI-generated summary. Not a replacement for QDP digest "
            "verification or the on-chain ERC-7007 proof check.")}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
