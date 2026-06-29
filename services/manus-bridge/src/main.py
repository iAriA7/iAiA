"""Pyraclaw Manus Bridge.

FastAPI bridge between Manus and live Brev sessions where Claude Code acts as the
CLI execution worker. The service is intentionally thin: it authenticates Manus,
tracks handoff/session state, QDP-seals consequential operations, and relays work
to the configured Brev/Cloudflare execution surface.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, HttpUrl


SERVICE_NAME = "manus-bridge"
SERVICE_VERSION = "0.1.0"
DEFAULT_BASE_URL = "http://localhost:8026"
DEFAULT_RELAY_URL = "https://pyraclaw-agent.dd7agents.workers.dev"
DEFAULT_PORT = 8026

PATENT_REF = "PCT/EP2025/080977 | US 19/541,276"
ORCID = "0009-0001-9561-5483"
OPERATOR = "DD7 International GmbH | Lord Byron Callaghan"

MANUS_BRIDGE_BASE_URL = os.getenv("MANUS_BRIDGE_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
MANUS_BRIDGE_RELAY_URL = os.getenv("MANUS_BRIDGE_RELAY_URL", DEFAULT_RELAY_URL).rstrip("/")
MANUS_BRIDGE_KEY = os.getenv("MANUS_BRIDGE_KEY", "dev-local-only-change-me")
MANUS_BRIDGE_RELAY_KEY = os.getenv("MANUS_BRIDGE_RELAY_KEY")
MANUS_BRIDGE_STATE_PATH = os.getenv(
    "MANUS_BRIDGE_STATE_PATH",
    "/tmp/manus-bridge-session.json",
)
MANUS_BRIDGE_LOCAL_ROOT = Path(os.getenv("MANUS_BRIDGE_LOCAL_ROOT", "/tmp/manus-bridge-files")).resolve()
MANUS_BRIDGE_DIRECT_HTTP = os.getenv("MANUS_BRIDGE_DIRECT_HTTP", "false").lower() in {
    "1",
    "true",
    "yes",
}

KNOWN_INSTANCES: Dict[str, Dict[str, str]] = {
    "nemoclaw-primary": {
        "id": "nemoclaw-primary",
        "hostname": "code-server0-c9wxiilip.brevlab.com",
        "role": "NemoClaw primary",
    },
    "nemoclaw-secondary": {
        "id": "nemoclaw-secondary",
        "hostname": "code-server0-wmdrrc1do.brevlab.com",
        "role": "NemoClaw secondary",
    },
    "h100-compute": {
        "id": "h100-compute",
        "hostname": "jupyter0-h8f02ie72.brevlab.com",
        "role": "H100 compute (80GB + A100 40GB)",
    },
    "openclaw-wash-1": {
        "id": "openclaw-wash-1",
        "hostname": "code-server0-9euiia2c0.brevlab.com",
        "role": "OpenClaw wash",
    },
    "openclaw-wash-2": {
        "id": "openclaw-wash-2",
        "hostname": "code-server0-jvcae818c.brevlab.com",
        "role": "OpenClaw wash",
    },
    "openclaw-wash-3": {
        "id": "openclaw-wash-3",
        "hostname": "code-server0-vs4828nq4.brevlab.com",
        "role": "OpenClaw wash",
    },
    "openclaw-wash-4": {
        "id": "openclaw-wash-4",
        "hostname": "code-server0-bf83x7lsp.brevlab.com",
        "role": "OpenClaw wash",
    },
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def model_to_dict(model: BaseModel) -> Dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json", exclude_none=True)  # type: ignore[attr-defined]
    return model.dict(exclude_none=True)


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def qdp_seal(payload: Any) -> Dict[str, str]:
    encoded = canonical_json(payload).encode("utf-8")
    sha256 = hashlib.sha256(encoded).hexdigest()
    sha3_256 = hashlib.sha3_256(encoded).hexdigest()
    return {
        "sha256": sha256,
        "sha3_256": sha3_256,
        "qdp_seal": f"qdp:{sha256}:{sha3_256}",
    }


def evidence_capsule(kind: str, payload: Any) -> Dict[str, Any]:
    seal = qdp_seal(payload)
    return {
        "id": f"ev-{uuid.uuid4().hex}",
        "kind": kind,
        "created_at": now_iso(),
        "service": SERVICE_NAME,
        "service_version": SERVICE_VERSION,
        "operator": OPERATOR,
        "patent": PATENT_REF,
        "orcid": ORCID,
        "payload_sha256": seal["sha256"],
        "payload_sha3_256": seal["sha3_256"],
        "qdp_seal": seal["qdp_seal"],
    }


def initial_state() -> Dict[str, Any]:
    return {
        "session_id": f"mb-{uuid.uuid4().hex}",
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "connected_instance": None,
        "connection_status": "disconnected",
        "active_tasks": {},
        "completed_tasks": {},
        "file_state": {},
        "terminal_history": [],
        "handoff_state": {
            "controller": "manus",
            "last_handoff_at": None,
            "last_handoff_id": None,
        },
        "evidence_capsules": [],
        "relay": {
            "url": MANUS_BRIDGE_RELAY_URL,
            "direct_http_enabled": MANUS_BRIDGE_DIRECT_HTTP,
        },
    }


STATE: Dict[str, Any] = initial_state()
STATE_LOCK = asyncio.Lock()


class ApiEnvelope(BaseModel):
    ok: bool
    qdp: Dict[str, str]
    data: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class ConnectRequest(BaseModel):
    instance: str = Field(..., description="Known instance ID or Brev hostname.")
    workspace: Optional[str] = Field(None, description="Preferred workspace path on the Brev instance.")
    callback_url: Optional[HttpUrl] = Field(None, description="Override callback URL for worker reports.")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DispatchRequest(BaseModel):
    objective: str = Field(..., min_length=1)
    task_id: Optional[str] = None
    instance: Optional[str] = Field(None, description="Known instance ID or hostname. Defaults to current session instance.")
    working_dir: str = "/workspace"
    priority: Literal["low", "normal", "high"] = "normal"
    claude_flags: List[str] = Field(default_factory=lambda: ["--dangerously-skip-permissions"])
    files: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TerminalRequest(BaseModel):
    command: str = Field(..., min_length=1)
    instance: Optional[str] = None
    cwd: Optional[str] = None
    timeout_seconds: int = Field(120, ge=1, le=3600)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FileSyncRequest(BaseModel):
    direction: Literal["push", "pull"]
    path: str = Field(..., description="Workspace-relative or absolute path on Brev.")
    instance: Optional[str] = None
    content: Optional[str] = Field(None, description="Inline content. Use `encoding=base64` for binary payloads.")
    encoding: Literal["utf-8", "base64"] = "utf-8"
    local_path: Optional[str] = Field(None, description="Optional local path under MANUS_BRIDGE_LOCAL_ROOT.")
    overwrite: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FileListRequest(BaseModel):
    path: str = "."
    instance: Optional[str] = None
    recursive: bool = False
    max_entries: int = Field(500, ge=1, le=5000)


class OrchestrateRequest(BaseModel):
    objective: str = Field(..., min_length=1)
    instance: Optional[str] = None
    task_id: Optional[str] = None
    working_dir: str = "/workspace"
    autonomy_level: Literal["supervised", "standard", "full"] = "standard"
    constraints: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class HandoffRequest(BaseModel):
    direction: Literal["manus_to_claude", "claude_to_manus"]
    task_id: Optional[str] = None
    instance: Optional[str] = None
    objective: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CallbackRequest(BaseModel):
    task_id: Optional[str] = None
    status: Literal["accepted", "running", "blocked", "completed", "failed"]
    result: Dict[str, Any] = Field(default_factory=dict)
    artifacts: List[str] = Field(default_factory=list)
    terminal_output: Optional[str] = None
    evidence_capsule: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


app = FastAPI(
    title="Pyraclaw Manus Bridge",
    version=SERVICE_VERSION,
    description=(
        "Authenticated API bridge for Manus handoff to Brev sessions running "
        "Claude Code as the CLI worker."
    ),
)


def require_api_key(
    x_manus_bridge_key: str = Header(..., alias="X-Manus-Bridge-Key"),
) -> None:
    if not hmac.compare_digest(x_manus_bridge_key, MANUS_BRIDGE_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid X-Manus-Bridge-Key",
        )


def resolve_instance(instance_ref: Optional[str]) -> Dict[str, str]:
    ref = instance_ref or (STATE.get("connected_instance") or {}).get("id")
    if not ref:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="no Brev instance selected; call /api/connect first or pass instance",
        )

    if ref in KNOWN_INSTANCES:
        return dict(KNOWN_INSTANCES[ref])

    for instance in KNOWN_INSTANCES.values():
        if ref == instance["hostname"]:
            return dict(instance)

    if ".brevlab.com" in ref:
        return {
            "id": ref.split(".", 1)[0],
            "hostname": ref,
            "role": "custom Brev instance",
        }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"unknown Brev instance: {ref}",
    )


def append_evidence(capsule: Dict[str, Any]) -> None:
    STATE.setdefault("evidence_capsules", []).append(capsule)
    STATE["evidence_capsules"] = STATE["evidence_capsules"][-500:]


def trim_terminal_history() -> None:
    STATE["terminal_history"] = STATE.get("terminal_history", [])[-200:]


def safe_local_path(local_path: str) -> Path:
    resolved = (MANUS_BRIDGE_LOCAL_ROOT / local_path).resolve() if not local_path.startswith("/") else Path(local_path).resolve()
    try:
        resolved.relative_to(MANUS_BRIDGE_LOCAL_ROOT)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"local_path must be under {MANUS_BRIDGE_LOCAL_ROOT}",
        ) from exc
    return resolved


async def persist_state() -> None:
    STATE["updated_at"] = now_iso()
    target = Path(MANUS_BRIDGE_STATE_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", delete=False, dir=str(target.parent), encoding="utf-8") as handle:
        json.dump(STATE, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp_name = handle.name
    Path(temp_name).replace(target)


def load_state() -> None:
    global STATE
    state_path = Path(MANUS_BRIDGE_STATE_PATH)
    if not state_path.exists():
        return
    try:
        persisted = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    base = initial_state()
    base.update(persisted)
    base.setdefault("relay", {})["url"] = MANUS_BRIDGE_RELAY_URL
    base.setdefault("relay", {})["direct_http_enabled"] = MANUS_BRIDGE_DIRECT_HTTP
    STATE = base


@app.on_event("startup")
async def startup() -> None:
    load_state()
    MANUS_BRIDGE_LOCAL_ROOT.mkdir(parents=True, exist_ok=True)


def relay_headers() -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if MANUS_BRIDGE_RELAY_KEY:
        headers["Authorization"] = f"Bearer {MANUS_BRIDGE_RELAY_KEY}"
    return headers


async def relay_post(path: str, payload: Dict[str, Any], instance: Dict[str, str]) -> Dict[str, Any]:
    candidates = [f"{MANUS_BRIDGE_RELAY_URL}{path}"]
    if not path.startswith("/api/"):
        candidates.append(f"{MANUS_BRIDGE_RELAY_URL}/api{path}")
    if MANUS_BRIDGE_DIRECT_HTTP:
        candidates.append(f"https://{instance['hostname']}{path}")
        if not path.startswith("/api/"):
            candidates.append(f"https://{instance['hostname']}/api{path}")

    relay_payload = {
        "bridge": {
            "service": SERVICE_NAME,
            "version": SERVICE_VERSION,
            "base_url": MANUS_BRIDGE_BASE_URL,
        },
        "instance": instance,
        "payload": payload,
    }
    seal = qdp_seal(relay_payload)
    relay_payload["qdp"] = seal

    attempts: List[Dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
        for url in candidates:
            try:
                response = await client.post(url, json=relay_payload, headers=relay_headers())
                content_type = response.headers.get("content-type", "")
                body: Any
                if "application/json" in content_type:
                    body = response.json()
                else:
                    body = response.text[:8000]
                attempt = {
                    "url": url,
                    "status_code": response.status_code,
                    "ok": 200 <= response.status_code < 300,
                    "body": body,
                }
                attempts.append(attempt)
                if attempt["ok"]:
                    return {
                        "ok": True,
                        "mode": "relay" if url.startswith(MANUS_BRIDGE_RELAY_URL) else "direct_http",
                        "url": url,
                        "response": body,
                        "attempts": attempts,
                    }
            except httpx.HTTPError as exc:
                attempts.append({"url": url, "ok": False, "error": str(exc)})

    return {
        "ok": False,
        "mode": "relay_failed",
        "attempts": attempts,
        "note": "No relay endpoint accepted the request; session state was still recorded locally.",
    }


def envelope(data: Dict[str, Any], ok: bool = True, error: Optional[str] = None) -> JSONResponse:
    sealed = qdp_seal({"ok": ok, "data": data, "error": error})
    status_code = 200 if ok else 502
    return JSONResponse(
        status_code=status_code,
        content=ApiEnvelope(ok=ok, qdp=sealed, data=data, error=error).dict(exclude_none=True),
    )


def instances_with_status() -> List[Dict[str, Any]]:
    connected = STATE.get("connected_instance") or {}
    result = []
    for instance in KNOWN_INSTANCES.values():
        item = dict(instance)
        item["status"] = "selected" if connected.get("id") == instance["id"] else "known"
        item["worker"] = "claude-code"
        result.append(item)
    return result


def claude_dispatch_payload(request: DispatchRequest, instance: Dict[str, str], capsule: Dict[str, Any]) -> Dict[str, Any]:
    task_id = request.task_id or f"task-{uuid.uuid4().hex}"
    callback_url = f"{MANUS_BRIDGE_BASE_URL}/api/callback"
    prompt = (
        "You are Claude Code running inside the selected Brev workspace. "
        "Execute the task surgically, preserve evidence, avoid unrelated changes, "
        "and report completion to the callback endpoint.\n\n"
        f"Task ID: {task_id}\n"
        f"Objective: {request.objective}\n"
        f"Working directory: {request.working_dir}\n"
        f"Callback: {callback_url}\n"
        f"Evidence capsule: {capsule['id']}\n"
    )
    return {
        "task_id": task_id,
        "worker": "claude-code",
        "worker_command": "claude",
        "claude_code": {
            "entrypoint": "claude",
            "flags": request.claude_flags,
            "prompt": prompt,
            "non_interactive": True,
        },
        "objective": request.objective,
        "working_dir": request.working_dir,
        "priority": request.priority,
        "files": request.files,
        "callback_url": callback_url,
        "evidence_capsule": capsule,
        "instance": instance,
        "metadata": request.metadata,
    }


def orchestration_payload(request: OrchestrateRequest, instance: Dict[str, str], capsule: Dict[str, Any]) -> Dict[str, Any]:
    task_id = request.task_id or f"orch-{uuid.uuid4().hex}"
    constraints = "\n".join(f"- {item}" for item in request.constraints) or "- No additional constraints supplied."
    deliverables = "\n".join(f"- {item}" for item in request.deliverables) or "- Report completed actions and artifacts."
    prompt = (
        "You are Claude Code acting as the Brev-side orchestration worker. "
        "Break the objective into minimal executable steps, run only necessary commands, "
        "record evidence, and call back when complete or blocked.\n\n"
        f"Task ID: {task_id}\n"
        f"Autonomy level: {request.autonomy_level}\n"
        f"Working directory: {request.working_dir}\n\n"
        f"Objective:\n{request.objective}\n\n"
        f"Constraints:\n{constraints}\n\n"
        f"Deliverables:\n{deliverables}\n\n"
        f"Callback: {MANUS_BRIDGE_BASE_URL}/api/callback\n"
        f"Evidence capsule: {capsule['id']}\n"
    )
    return {
        "task_id": task_id,
        "worker": "claude-code",
        "mode": "orchestration_handoff",
        "claude_code": {
            "entrypoint": "claude",
            "flags": ["--dangerously-skip-permissions"],
            "prompt": prompt,
            "non_interactive": True,
        },
        "objective": request.objective,
        "working_dir": request.working_dir,
        "autonomy_level": request.autonomy_level,
        "constraints": request.constraints,
        "deliverables": request.deliverables,
        "callback_url": f"{MANUS_BRIDGE_BASE_URL}/api/callback",
        "evidence_capsule": capsule,
        "instance": instance,
        "metadata": request.metadata,
    }


@app.get("/health")
async def health() -> JSONResponse:
    data = {
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "status": "ok",
        "base_url": MANUS_BRIDGE_BASE_URL,
        "port": DEFAULT_PORT,
        "relay_url": MANUS_BRIDGE_RELAY_URL,
        "session_id": STATE.get("session_id"),
        "connection_status": STATE.get("connection_status"),
        "connected_instance": STATE.get("connected_instance"),
        "known_instance_count": len(KNOWN_INSTANCES),
        "active_task_count": len(STATE.get("active_tasks", {})),
        "worker": "claude-code",
        "qdp": qdp_seal({"service": SERVICE_NAME, "session_id": STATE.get("session_id")}),
    }
    return JSONResponse(content=data)


@app.get("/api/base-url", dependencies=[Depends(require_api_key)])
async def base_url() -> JSONResponse:
    return envelope({"base_url": MANUS_BRIDGE_BASE_URL, "callback_url": f"{MANUS_BRIDGE_BASE_URL}/api/callback"})


@app.get("/api/instances", dependencies=[Depends(require_api_key)])
async def list_instances() -> JSONResponse:
    return envelope({"instances": instances_with_status(), "relay_url": MANUS_BRIDGE_RELAY_URL})


@app.post("/api/connect", dependencies=[Depends(require_api_key)])
async def connect(request: ConnectRequest) -> JSONResponse:
    instance = resolve_instance(request.instance)
    request_payload = model_to_dict(request)
    capsule = evidence_capsule("connect", {"request": request_payload, "instance": instance})
    relay_payload = {"action": "connect", "workspace": request.workspace, "callback_url": str(request.callback_url) if request.callback_url else None}
    relay_result = await relay_post("/api/connect", relay_payload, instance)

    async with STATE_LOCK:
        STATE["connected_instance"] = instance
        STATE["connection_status"] = "connected" if relay_result.get("ok") else "selected_relay_unverified"
        STATE.setdefault("file_state", {})[instance["id"]] = {"workspace": request.workspace or "/workspace"}
        append_evidence(capsule)
        await persist_state()

    return envelope(
        {
            "instance": instance,
            "connection_status": STATE["connection_status"],
            "evidence_capsule": capsule,
            "relay": relay_result,
        }
    )


@app.post("/api/dispatch", dependencies=[Depends(require_api_key)])
async def dispatch(request: DispatchRequest) -> JSONResponse:
    instance = resolve_instance(request.instance)
    request_payload = model_to_dict(request)
    capsule = evidence_capsule("dispatch", {"request": request_payload, "instance": instance})
    task_payload = claude_dispatch_payload(request, instance, capsule)
    relay_result = await relay_post("/api/dispatch", task_payload, instance)

    async with STATE_LOCK:
        STATE.setdefault("active_tasks", {})[task_payload["task_id"]] = {
            "task_id": task_payload["task_id"],
            "kind": "dispatch",
            "status": "dispatched" if relay_result.get("ok") else "queued_relay_unverified",
            "objective": request.objective,
            "instance": instance,
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "evidence_capsule_id": capsule["id"],
        }
        append_evidence(capsule)
        await persist_state()

    return envelope({"task": task_payload, "evidence_capsule": capsule, "relay": relay_result})


@app.post("/api/terminal", dependencies=[Depends(require_api_key)])
async def terminal(request: TerminalRequest) -> JSONResponse:
    instance = resolve_instance(request.instance)
    request_payload = model_to_dict(request)
    capsule = evidence_capsule("terminal", {"request": request_payload, "instance": instance})
    relay_payload = {
        "action": "terminal",
        "command": request.command,
        "cwd": request.cwd,
        "timeout_seconds": request.timeout_seconds,
        "evidence_capsule": capsule,
        "metadata": request.metadata,
    }
    relay_result = await relay_post("/api/terminal", relay_payload, instance)

    async with STATE_LOCK:
        STATE.setdefault("terminal_history", []).append(
            {
                "at": now_iso(),
                "instance": instance,
                "command": request.command,
                "cwd": request.cwd,
                "relay_ok": relay_result.get("ok"),
                "evidence_capsule_id": capsule["id"],
            }
        )
        trim_terminal_history()
        append_evidence(capsule)
        await persist_state()

    return envelope({"evidence_capsule": capsule, "relay": relay_result})


@app.post("/api/files/sync", dependencies=[Depends(require_api_key)])
async def files_sync(request: FileSyncRequest) -> JSONResponse:
    instance = resolve_instance(request.instance)
    request_payload = model_to_dict(request)
    content = request.content

    if request.direction == "push" and request.local_path and content is None:
        local = safe_local_path(request.local_path)
        if not local.exists() or not local.is_file():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="local_path not found")
        raw = local.read_bytes()
        content = base64.b64encode(raw).decode("ascii")
        request_payload["content"] = "<loaded-from-local-path>"
        request_payload["encoding"] = "base64"

    capsule_payload = dict(request_payload)
    if content is not None:
        capsule_payload["content_sha256"] = hashlib.sha256(content.encode("utf-8")).hexdigest()
        capsule_payload["content"] = "<redacted>"
    capsule = evidence_capsule("file_sync", {"request": capsule_payload, "instance": instance})

    relay_payload = {
        "action": "files_sync",
        "direction": request.direction,
        "path": request.path,
        "content": content,
        "encoding": "base64" if request.local_path and content and request.direction == "push" else request.encoding,
        "overwrite": request.overwrite,
        "evidence_capsule": capsule,
        "metadata": request.metadata,
    }
    relay_result = await relay_post("/api/files/sync", relay_payload, instance)

    written_local_path: Optional[str] = None
    if request.direction == "pull" and request.local_path and relay_result.get("ok"):
        response = relay_result.get("response")
        pulled_content: Optional[str] = None
        pulled_encoding = request.encoding
        if isinstance(response, dict):
            pulled_content = response.get("content") or response.get("payload", {}).get("content")
            pulled_encoding = response.get("encoding") or response.get("payload", {}).get("encoding") or request.encoding
        if pulled_content is not None:
            local = safe_local_path(request.local_path)
            if local.exists() and not request.overwrite:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="local_path exists; set overwrite=true")
            local.parent.mkdir(parents=True, exist_ok=True)
            if pulled_encoding == "base64":
                local.write_bytes(base64.b64decode(pulled_content))
            else:
                local.write_text(pulled_content, encoding="utf-8")
            written_local_path = str(local)

    async with STATE_LOCK:
        STATE.setdefault("file_state", {}).setdefault(instance["id"], {})[request.path] = {
            "direction": request.direction,
            "updated_at": now_iso(),
            "relay_ok": relay_result.get("ok"),
            "evidence_capsule_id": capsule["id"],
        }
        append_evidence(capsule)
        await persist_state()

    return envelope({"evidence_capsule": capsule, "written_local_path": written_local_path, "relay": relay_result})


@app.post("/api/files/list", dependencies=[Depends(require_api_key)])
async def files_list(request: FileListRequest) -> JSONResponse:
    instance = resolve_instance(request.instance)
    request_payload = model_to_dict(request)
    relay_payload = {"action": "files_list", **request_payload}
    relay_result = await relay_post("/api/files/list", relay_payload, instance)
    return envelope({"instance": instance, "path": request.path, "relay": relay_result})


@app.post("/api/orchestrate", dependencies=[Depends(require_api_key)])
async def orchestrate(request: OrchestrateRequest) -> JSONResponse:
    instance = resolve_instance(request.instance)
    request_payload = model_to_dict(request)
    capsule = evidence_capsule("orchestrate", {"request": request_payload, "instance": instance})
    task_payload = orchestration_payload(request, instance, capsule)
    relay_result = await relay_post("/api/orchestrate", task_payload, instance)

    async with STATE_LOCK:
        STATE.setdefault("active_tasks", {})[task_payload["task_id"]] = {
            "task_id": task_payload["task_id"],
            "kind": "orchestration",
            "status": "dispatched" if relay_result.get("ok") else "queued_relay_unverified",
            "objective": request.objective,
            "autonomy_level": request.autonomy_level,
            "instance": instance,
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "evidence_capsule_id": capsule["id"],
        }
        STATE.setdefault("handoff_state", {})["controller"] = "claude-code" if request.autonomy_level in {"standard", "full"} else "manus"
        append_evidence(capsule)
        await persist_state()

    return envelope({"task": task_payload, "evidence_capsule": capsule, "relay": relay_result})


@app.get("/api/session", dependencies=[Depends(require_api_key)])
async def session() -> JSONResponse:
    return envelope({"session": STATE})


@app.post("/api/handoff", dependencies=[Depends(require_api_key)])
async def handoff(request: HandoffRequest) -> JSONResponse:
    instance = resolve_instance(request.instance)
    request_payload = model_to_dict(request)
    capsule = evidence_capsule("handoff", {"request": request_payload, "instance": instance})
    next_controller = "claude-code" if request.direction == "manus_to_claude" else "manus"
    handoff_id = f"handoff-{uuid.uuid4().hex}"
    relay_payload = {
        "action": "handoff",
        "handoff_id": handoff_id,
        "direction": request.direction,
        "task_id": request.task_id,
        "objective": request.objective,
        "context": request.context,
        "next_controller": next_controller,
        "evidence_capsule": capsule,
        "metadata": request.metadata,
    }
    relay_result = await relay_post("/api/handoff", relay_payload, instance)

    async with STATE_LOCK:
        STATE["handoff_state"] = {
            "controller": next_controller,
            "last_handoff_at": now_iso(),
            "last_handoff_id": handoff_id,
            "direction": request.direction,
            "task_id": request.task_id,
            "relay_ok": relay_result.get("ok"),
        }
        append_evidence(capsule)
        await persist_state()

    return envelope({"handoff_id": handoff_id, "handoff_state": STATE["handoff_state"], "evidence_capsule": capsule, "relay": relay_result})


@app.post("/api/callback", dependencies=[Depends(require_api_key)])
async def callback(request: CallbackRequest) -> JSONResponse:
    request_payload = model_to_dict(request)
    capsule = evidence_capsule("callback", {"request": request_payload})
    task_id = request.task_id or f"callback-{uuid.uuid4().hex}"

    async with STATE_LOCK:
        active = STATE.setdefault("active_tasks", {})
        completed = STATE.setdefault("completed_tasks", {})
        task_record = active.get(task_id, {"task_id": task_id, "kind": "callback_only"})
        task_record.update(
            {
                "status": request.status,
                "result": request.result,
                "artifacts": request.artifacts,
                "terminal_output": request.terminal_output,
                "worker_evidence_capsule": request.evidence_capsule,
                "bridge_callback_evidence_capsule_id": capsule["id"],
                "updated_at": now_iso(),
            }
        )
        if request.status in {"completed", "failed"}:
            completed[task_id] = task_record
            active.pop(task_id, None)
        else:
            active[task_id] = task_record
        append_evidence(capsule)
        await persist_state()

    return envelope({"accepted": True, "task_id": task_id, "status": request.status, "evidence_capsule": capsule})


@app.get("/")
async def root() -> JSONResponse:
    return JSONResponse(
        content={
            "service": SERVICE_NAME,
            "version": SERVICE_VERSION,
            "health": "/health",
            "base_url_endpoint": "/api/base-url",
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=DEFAULT_PORT, reload=False)
