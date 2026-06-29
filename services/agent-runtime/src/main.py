"""
Agent Runtime Service — PyraClaw Manus-Style Tool-Calling Agent Engine
Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

Provides:
  - Tool registry (register, invoke, list)
  - Task planner (decompose goals into typed steps)
  - Step executor with retry and evidence sealing
  - Short-term session memory + long-term persistent memory
  - Agent lifecycle management (create, activate, retire)
  - Full audit trail via QDP sealing on every execution

DD7 International GmbH | MINTED_GREEN | SURGICAL
"""

import asyncio
import hashlib
import json
import time
import urllib.parse
import uuid
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# ── Constants ────────────────────────────────────────────────────────────────
SERVICE_NAME    = "agent-runtime"
SERVICE_VERSION = "1.0.0"
PORT            = 8010
START_TIME      = time.time()

SWARM_URL       = "http://swarm-manager:8005"

MAX_STEPS       = 20
STEP_TIMEOUT    = 30.0   # seconds per tool call
MAX_RETRIES     = 3

# Allowlist of hostnames the http_get/http_post tools may contact.
# These are the internal pyraclaw-mesh service names.
_ALLOWED_HOSTS = {
    "freedom-engine", "orchestrator", "engine-adapter", "rag-gateway",
    "swarm-manager", "rsfs-core", "deploy-gate", "evidence-ledger",
    "agent-runtime", "business-hub", "superstructure",
    "neural-mesh", "frequency-engine", "cortex-mapper",
    "lorawan-bridge", "fractal-forge",
    "nemoclaw-router", "nemoclaw-0", "nemoclaw-1", "nemoclaw-2",
    "customer-assistant", "prometheus", "postgres", "qdrant", "redis",
}


def _validate_tool_url(url: str) -> str:
    """Validate URL against mesh allowlist and return a sanitized copy.

    Reconstructs the URL from its parsed components so the returned string
    is never a direct alias of user-supplied input, giving static analysis
    tools a clear sanitization boundary.
    """
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported scheme '{parsed.scheme}': only http/https allowed")
    hostname = parsed.hostname or ""
    if hostname not in _ALLOWED_HOSTS:
        raise ValueError(
            f"Host '{hostname}' is not in the pyraclaw-mesh allowlist. "
            "Only internal service names may be targeted by http tools."
        )
    # Reconstruct from validated components — never return the raw user string
    netloc = parsed.netloc
    path   = parsed.path   or "/"
    query  = parsed.query  or ""
    fragment = ""           # strip fragments for safety
    return urllib.parse.urlunparse((parsed.scheme, netloc, path, "", query, fragment))

# ── QDP Sealing ──────────────────────────────────────────────────────────────
def qdp_seal(payload: Any) -> Dict[str, str]:
    data = json.dumps(payload, sort_keys=True, default=str).encode()
    return {
        "sha256":   hashlib.sha256(data).hexdigest(),
        "sha512":   hashlib.sha512(data).hexdigest(),
        "sha3_256": hashlib.sha3_256(data).hexdigest(),
        "sha3_512": hashlib.sha3_512(data).hexdigest(),
        "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

# ── Built-in Tools ───────────────────────────────────────────────────────────
BUILTIN_TOOLS: Dict[str, Dict[str, Any]] = {
    "http_get": {
        "name": "http_get",
        "description": "Perform an HTTP GET request and return the response body",
        "parameters": {"url": "string", "headers": "object (optional)"},
        "builtin": True,
    },
    "http_post": {
        "name": "http_post",
        "description": "Perform an HTTP POST request with a JSON body",
        "parameters": {"url": "string", "body": "object", "headers": "object (optional)"},
        "builtin": True,
    },
    "memory_store": {
        "name": "memory_store",
        "description": "Persist a key-value pair in long-term agent memory",
        "parameters": {"key": "string", "value": "any", "agent_id": "string (optional)"},
        "builtin": True,
    },
    "memory_recall": {
        "name": "memory_recall",
        "description": "Retrieve a value from long-term agent memory by key",
        "parameters": {"key": "string", "agent_id": "string (optional)"},
        "builtin": True,
    },
    "swarm_dispatch": {
        "name": "swarm_dispatch",
        "description": "Dispatch a sub-task to the PyraClaw swarm manager",
        "parameters": {"role": "string", "task": "string", "metadata": "object (optional)"},
        "builtin": True,
    },
    "evidence_seal": {
        "name": "evidence_seal",
        "description": "QDP-seal an arbitrary payload and store in the evidence ledger",
        "parameters": {"record_type": "string", "payload": "object"},
        "builtin": True,
    },
    "plan_steps": {
        "name": "plan_steps",
        "description": "Decompose a goal into an ordered list of execution steps",
        "parameters": {"goal": "string", "context": "object (optional)"},
        "builtin": True,
    },
}

# ── In-memory State ──────────────────────────────────────────────────────────
agents:        Dict[str, Dict[str, Any]] = {}   # agent_id -> agent record
tasks:         Dict[str, Dict[str, Any]] = {}   # task_id  -> task record
session_mem:   Dict[str, Dict[str, Any]] = {}   # session_id -> {key: val}
long_term_mem: Dict[str, Dict[str, Any]] = {}   # agent_id  -> {key: val}
tool_registry: Dict[str, Dict[str, Any]] = dict(BUILTIN_TOOLS)

# ── Pydantic Models ──────────────────────────────────────────────────────────

class AgentCreateRequest(BaseModel):
    name: str
    role: str = Field(default="worker")
    system_prompt: str = Field(default="You are a capable PyraClaw agent.")
    tools: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

class AgentRecord(BaseModel):
    agent_id: str
    name: str
    role: str
    status: str
    created_at: float
    task_count: int
    tools: List[str]
    system_prompt: str

class ToolRegisterRequest(BaseModel):
    name: str
    description: str
    parameters: Dict[str, str]
    endpoint: Optional[str] = None

class StepSpec(BaseModel):
    step_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    tool: str
    args: Dict[str, Any] = Field(default_factory=dict)
    description: str = ""

class TaskCreateRequest(BaseModel):
    goal: str
    agent_id: Optional[str] = None
    steps: List[StepSpec] = Field(default_factory=list)
    auto_plan: bool = Field(default=False, description="Auto-decompose goal into steps")
    metadata: Dict[str, Any] = Field(default_factory=dict)

class StepResult(BaseModel):
    step_id: str
    tool: str
    status: str
    output: Any
    duration_ms: float
    retries: int
    seal: Dict[str, str]

class TaskResult(BaseModel):
    task_id: str
    agent_id: Optional[str]
    goal: str
    status: str
    steps_total: int
    steps_done: int
    step_results: List[StepResult]
    started_at: float
    finished_at: Optional[float]
    seal: Dict[str, str]

class MemoryStoreRequest(BaseModel):
    agent_id: str
    key: str
    value: Any

class MemoryRecallResponse(BaseModel):
    agent_id: str
    key: str
    value: Any
    found: bool

# ── Tool Executor ────────────────────────────────────────────────────────────

async def _execute_builtin(tool_name: str, args: Dict[str, Any]) -> Any:
    """Execute a built-in tool."""
    if tool_name == "http_get":
        safe_url = _validate_tool_url(args["url"])
        async with httpx.AsyncClient(timeout=STEP_TIMEOUT) as client:
            headers = args.get("headers", {})
            r = await client.get(safe_url, headers=headers)
            return {"status_code": r.status_code, "body": r.text[:4096]}

    if tool_name == "http_post":
        safe_url = _validate_tool_url(args["url"])
        async with httpx.AsyncClient(timeout=STEP_TIMEOUT) as client:
            headers = args.get("headers", {})
            r = await client.post(safe_url, json=args.get("body", {}), headers=headers)
            return {"status_code": r.status_code, "body": r.text[:4096]}

    if tool_name == "memory_store":
        agent_id = args.get("agent_id", "_global")
        if agent_id not in long_term_mem:
            long_term_mem[agent_id] = {}
        long_term_mem[agent_id][args["key"]] = args["value"]
        return {"stored": True, "key": args["key"]}

    if tool_name == "memory_recall":
        agent_id = args.get("agent_id", "_global")
        mem = long_term_mem.get(agent_id, {})
        val = mem.get(args["key"])
        return {"found": val is not None, "key": args["key"], "value": val}

    if tool_name == "swarm_dispatch":
        async with httpx.AsyncClient(timeout=STEP_TIMEOUT) as client:
            payload = {
                "role": args.get("role", "worker"),
                "count": 1,
                "metadata": {"task": args.get("task", ""), **args.get("metadata", {})},
            }
            r = await client.post(f"{SWARM_URL}/api/swarm/spawn", json=payload)
            return r.json()

    if tool_name == "evidence_seal":
        seal = qdp_seal(args.get("payload", {}))
        return {"record_type": args.get("record_type", "generic"), "seal": seal}

    if tool_name == "plan_steps":
        goal = args.get("goal", "")
        context = args.get("context", {})
        # Deterministic template-based planner (no LLM required for baseline)
        steps = _template_planner(goal, context)
        return {"goal": goal, "steps": steps, "count": len(steps)}

    raise ValueError(f"Unknown built-in tool: {tool_name}")


def _template_planner(goal: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Lightweight template planner — decomposes goal into canonical steps."""
    goal_lower = goal.lower()

    if any(kw in goal_lower for kw in ["analyse", "analyze", "report", "assess"]):
        return [
            {"tool": "http_get",     "description": "Gather data", "args": {}},
            {"tool": "memory_store", "description": "Cache gathered data", "args": {}},
            {"tool": "evidence_seal","description": "Seal analysis record", "args": {}},
        ]
    if any(kw in goal_lower for kw in ["dispatch", "delegate", "assign", "route"]):
        return [
            {"tool": "swarm_dispatch","description": "Dispatch to swarm worker", "args": {}},
            {"tool": "evidence_seal", "description": "Seal dispatch record", "args": {}},
        ]
    if any(kw in goal_lower for kw in ["store", "save", "persist", "remember"]):
        return [
            {"tool": "memory_store", "description": "Persist to long-term memory", "args": {}},
        ]
    # Default plan
    return [
        {"tool": "http_post",    "description": "Execute primary action", "args": {}},
        {"tool": "memory_store", "description": "Store result",           "args": {}},
        {"tool": "evidence_seal","description": "Seal output",            "args": {}},
    ]


async def _run_step(step: StepSpec) -> StepResult:
    t0 = time.time()
    retries = 0
    output = None
    status = "error"

    tool_def = tool_registry.get(step.tool)
    if not tool_def:
        return StepResult(
            step_id=step.step_id, tool=step.tool,
            status="error", output=f"Unknown tool: {step.tool}",
            duration_ms=0.0, retries=0,
            seal=qdp_seal({"step_id": step.step_id, "error": "unknown_tool"}),
        )

    last_err: Optional[str] = None
    while retries <= MAX_RETRIES:
        try:
            if tool_def.get("builtin"):
                output = await _execute_builtin(step.tool, step.args)
            else:
                # External tool via registered endpoint
                endpoint = tool_def.get("endpoint", "")
                async with httpx.AsyncClient(timeout=STEP_TIMEOUT) as client:
                    r = await client.post(endpoint, json=step.args)
                    output = r.json()
            status = "done"
            break
        except Exception as exc:
            last_err = str(exc)
            retries += 1
            await asyncio.sleep(0.5 * retries)

    if status != "done":
        output = {"error": last_err, "retries": retries}

    duration_ms = round((time.time() - t0) * 1000, 2)
    seal = qdp_seal({"step_id": step.step_id, "tool": step.tool, "output": output})
    return StepResult(
        step_id=step.step_id, tool=step.tool, status=status,
        output=output, duration_ms=duration_ms, retries=retries, seal=seal,
    )

# ── FastAPI App ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="PyraClaw Agent Runtime",
    version=SERVICE_VERSION,
    description="Manus-Style Tool-Calling Agent Engine — MINTED_GREEN | SURGICAL",
)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime": round(time.time() - START_TIME, 2),
        "agents": len(agents),
        "tools": len(tool_registry),
        "tasks": len(tasks),
    }


# ── Agent Endpoints ──────────────────────────────────────────────────────────

@app.post("/api/agents/create", response_model=AgentRecord)
async def create_agent(req: AgentCreateRequest):
    agent_id = f"agt-{uuid.uuid4().hex[:10]}"
    record: Dict[str, Any] = {
        "agent_id": agent_id,
        "name": req.name,
        "role": req.role,
        "status": "active",
        "created_at": time.time(),
        "task_count": 0,
        "tools": req.tools or list(BUILTIN_TOOLS.keys()),
        "system_prompt": req.system_prompt,
        "metadata": req.metadata,
    }
    agents[agent_id] = record
    long_term_mem[agent_id] = {}
    return AgentRecord(**{k: record[k] for k in AgentRecord.model_fields})


@app.get("/api/agents", response_model=List[AgentRecord])
async def list_agents(role: Optional[str] = None, status: Optional[str] = None):
    result = list(agents.values())
    if role:
        result = [a for a in result if a["role"] == role]
    if status:
        result = [a for a in result if a["status"] == status]
    return [AgentRecord(**{k: a[k] for k in AgentRecord.model_fields}) for a in result]


@app.get("/api/agents/{agent_id}", response_model=AgentRecord)
async def get_agent(agent_id: str):
    if agent_id not in agents:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")
    a = agents[agent_id]
    return AgentRecord(**{k: a[k] for k in AgentRecord.model_fields})


@app.delete("/api/agents/{agent_id}")
async def retire_agent(agent_id: str):
    if agent_id not in agents:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")
    agents[agent_id]["status"] = "retired"
    return {"retired": agent_id, "timestamp": time.time()}


# ── Tool Registry Endpoints ──────────────────────────────────────────────────

@app.post("/api/tools/register")
async def register_tool(req: ToolRegisterRequest):
    if req.name in BUILTIN_TOOLS:
        raise HTTPException(status_code=409, detail=f"Cannot override built-in tool: {req.name}")
    tool_registry[req.name] = req.model_dump()
    return {"registered": req.name, "total_tools": len(tool_registry)}


@app.get("/api/tools")
async def list_tools():
    return {
        "total": len(tool_registry),
        "builtin": list(BUILTIN_TOOLS.keys()),
        "custom": [k for k in tool_registry if k not in BUILTIN_TOOLS],
    }


# ── Task Endpoints ───────────────────────────────────────────────────────────

@app.post("/api/tasks/run", response_model=TaskResult)
async def run_task(req: TaskCreateRequest):
    task_id = f"tsk-{uuid.uuid4().hex[:10]}"
    started_at = time.time()

    # Resolve or auto-create agent
    agent_id = req.agent_id
    if agent_id and agent_id not in agents:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")

    # Auto-plan if requested
    steps = req.steps
    if req.auto_plan and not steps:
        plan_output = await _execute_builtin("plan_steps", {"goal": req.goal, "context": req.metadata})
        steps = [StepSpec(tool=s["tool"], description=s.get("description", ""), args=s.get("args", {}))
                 for s in plan_output["steps"]]

    if len(steps) > MAX_STEPS:
        raise HTTPException(status_code=400, detail=f"Too many steps: max {MAX_STEPS}")

    # Execute steps sequentially
    step_results: List[StepResult] = []
    for step in steps:
        sr = await _run_step(step)
        step_results.append(sr)
        if sr.status == "error":
            break  # halt on failure

    done_count = sum(1 for sr in step_results if sr.status == "done")
    final_status = "completed" if done_count == len(steps) else "partial" if done_count > 0 else "failed"
    finished_at = time.time()

    # Increment agent task counter
    if agent_id and agent_id in agents:
        agents[agent_id]["task_count"] += 1

    task_record: Dict[str, Any] = {
        "task_id": task_id,
        "agent_id": agent_id,
        "goal": req.goal,
        "status": final_status,
        "steps_total": len(steps),
        "steps_done": done_count,
        "step_results": [sr.model_dump() for sr in step_results],
        "started_at": started_at,
        "finished_at": finished_at,
    }
    seal = qdp_seal(task_record)
    task_record["seal"] = seal
    tasks[task_id] = task_record

    return TaskResult(
        task_id=task_id, agent_id=agent_id, goal=req.goal,
        status=final_status, steps_total=len(steps), steps_done=done_count,
        step_results=step_results, started_at=started_at, finished_at=finished_at,
        seal=seal,
    )


@app.get("/api/tasks/{task_id}", response_model=TaskResult)
async def get_task(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    t = tasks[task_id]
    step_results = [StepResult(**sr) for sr in t["step_results"]]
    return TaskResult(
        task_id=t["task_id"], agent_id=t["agent_id"], goal=t["goal"],
        status=t["status"], steps_total=t["steps_total"], steps_done=t["steps_done"],
        step_results=step_results, started_at=t["started_at"],
        finished_at=t.get("finished_at"), seal=t["seal"],
    )


@app.get("/api/tasks", response_model=List[Dict[str, Any]])
async def list_tasks(status: Optional[str] = None, agent_id: Optional[str] = None):
    result = list(tasks.values())
    if status:
        result = [t for t in result if t["status"] == status]
    if agent_id:
        result = [t for t in result if t.get("agent_id") == agent_id]
    return [{"task_id": t["task_id"], "goal": t["goal"], "status": t["status"],
             "steps_done": t["steps_done"], "steps_total": t["steps_total"],
             "started_at": t["started_at"]} for t in result]


# ── Memory Endpoints ─────────────────────────────────────────────────────────

@app.post("/api/memory/store")
async def store_memory_ep(req: MemoryStoreRequest):
    if req.agent_id not in long_term_mem:
        long_term_mem[req.agent_id] = {}
    long_term_mem[req.agent_id][req.key] = req.value
    return {"stored": True, "agent_id": req.agent_id, "key": req.key}


@app.get("/api/memory/{agent_id}/{key}", response_model=MemoryRecallResponse)
async def recall_memory(agent_id: str, key: str):
    mem = long_term_mem.get(agent_id, {})
    val = mem.get(key)
    return MemoryRecallResponse(agent_id=agent_id, key=key, value=val, found=val is not None)


@app.get("/api/memory/{agent_id}")
async def list_memory(agent_id: str):
    mem = long_term_mem.get(agent_id, {})
    return {"agent_id": agent_id, "keys": list(mem.keys()), "count": len(mem)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
