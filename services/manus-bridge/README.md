# Manus Bridge

**Manus Bridge** is a small FastAPI service that lets Manus hand off work to a live Brev session where **Claude Code** is the CLI worker. It authenticates incoming bridge calls, tracks the active session, QDP-seals consequential operations, creates evidence capsules, and relays dispatches through the configured Brev relay surface.

| Field | Value |
| --- | --- |
| Service path | `services/manus-bridge/` |
| Default port | `8026` |
| Default base URL | `http://localhost:8026` |
| Base URL env var | `MANUS_BRIDGE_BASE_URL` |
| Default relay | `https://pyraclaw-agent.dd7agents.workers.dev` |
| Auth header | `X-Manus-Bridge-Key` |
| Worker | `claude-code` |
| Evidence | SHA-256 + SHA3-256 QDP seal per consequential operation |
| Operator | DD7 International GmbH \| Lord Byron Callaghan |

## Purpose

The service is designed for orchestration handoff, not for local execution. Manus sends an authenticated request to this API. The bridge resolves the target Brev instance, packages the task in a Claude Code-compatible format, attaches a QDP evidence capsule, records session state, and relays the request to the configured Cloudflare Worker or direct Brev HTTP target.

## Known Brev Instances

| ID | Hostname | Role |
| --- | --- | --- |
| `nemoclaw-primary` | `code-server0-c9wxiilip.brevlab.com` | NemoClaw primary |
| `nemoclaw-secondary` | `code-server0-wmdrrc1do.brevlab.com` | NemoClaw secondary |
| `h100-compute` | `jupyter0-h8f02ie72.brevlab.com` | H100 compute (80GB + A100 40GB) |
| `openclaw-wash-1` | `code-server0-9euiia2c0.brevlab.com` | OpenClaw wash |
| `openclaw-wash-2` | `code-server0-jvcae818c.brevlab.com` | OpenClaw wash |
| `openclaw-wash-3` | `code-server0-vs4828nq4.brevlab.com` | OpenClaw wash |
| `openclaw-wash-4` | `code-server0-bf83x7lsp.brevlab.com` | OpenClaw wash |

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `MANUS_BRIDGE_BASE_URL` | `http://localhost:8026` | Public URL Manus should use to reach this service. |
| `MANUS_BRIDGE_KEY` | `dev-local-only-change-me` | Required value for the `X-Manus-Bridge-Key` header. Set this in production. |
| `MANUS_BRIDGE_RELAY_URL` | `https://pyraclaw-agent.dd7agents.workers.dev` | Relay endpoint used to reach Brev. |
| `MANUS_BRIDGE_RELAY_KEY` | unset | Optional bearer token sent to the relay. |
| `MANUS_BRIDGE_STATE_PATH` | `/tmp/manus-bridge-session.json` | JSON file used to persist session state. |
| `MANUS_BRIDGE_LOCAL_ROOT` | `/tmp/manus-bridge-files` | Safe root for optional local file push/pull operations. |
| `MANUS_BRIDGE_DIRECT_HTTP` | `false` | Also attempt direct HTTPS calls to the Brev hostname after relay attempts. |

## Run Locally

```bash
cd services/manus-bridge
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export MANUS_BRIDGE_KEY='replace-with-a-strong-key'
export MANUS_BRIDGE_BASE_URL='http://localhost:8026'
uvicorn src.main:app --host 0.0.0.0 --port 8026
```

The health endpoint is intentionally unauthenticated for simple liveness checks:

```bash
curl http://localhost:8026/health
```

All `/api/*` endpoints require the bridge key:

```bash
curl -H "X-Manus-Bridge-Key: $MANUS_BRIDGE_KEY" \
  http://localhost:8026/api/base-url
```

## Run with Docker

```bash
cd services/manus-bridge
docker build -t manus-bridge .
docker run --rm -p 8026:8026 \
  -e MANUS_BRIDGE_KEY='replace-with-a-strong-key' \
  -e MANUS_BRIDGE_BASE_URL='http://localhost:8026' \
  manus-bridge
```

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Service health, selected instance, session ID, active task count, and QDP status seal. |
| `GET` | `/api/base-url` | Returns the current bridge base URL and callback URL. |
| `GET` | `/api/instances` | Lists known Brev instances with role and selection status. |
| `POST` | `/api/connect` | Selects a Brev instance by ID or hostname and verifies relay reachability when possible. |
| `POST` | `/api/dispatch` | Dispatches a single task to Claude Code on the selected Brev instance. |
| `POST` | `/api/terminal` | Relays a terminal command to the Brev terminal surface. |
| `POST` | `/api/files/sync` | Pushes or pulls file content through the relay. |
| `POST` | `/api/files/list` | Lists files in the Brev workspace through the relay. |
| `POST` | `/api/orchestrate` | Hands a high-level objective to Claude Code for stepwise execution. |
| `GET` | `/api/session` | Returns in-memory and persisted session state. |
| `POST` | `/api/handoff` | Transfers orchestration control between Manus and Claude Code. |
| `POST` | `/api/callback` | Accepts worker status and result reports from Claude Code. |

## Basic Flow

A normal handoff starts by asking the bridge for its base URL, connecting to a known Brev instance, and then dispatching either a concrete command-level task or a broader orchestration objective. The bridge records the handoff and accepts callback updates from the worker.

```bash
export BRIDGE=http://localhost:8026
export KEY='replace-with-a-strong-key'

curl -X POST "$BRIDGE/api/connect" \
  -H "Content-Type: application/json" \
  -H "X-Manus-Bridge-Key: $KEY" \
  -d '{"instance":"nemoclaw-primary","workspace":"/workspace/pyraclaw"}'

curl -X POST "$BRIDGE/api/dispatch" \
  -H "Content-Type: application/json" \
  -H "X-Manus-Bridge-Key: $KEY" \
  -d '{
    "objective":"Inspect repository status and report blockers.",
    "working_dir":"/workspace/pyraclaw",
    "priority":"normal"
  }'
```

## Claude Code Payload

Dispatch and orchestration requests are converted into a worker payload with the following stable fields.

| Field | Meaning |
| --- | --- |
| `task_id` | Bridge-generated or caller-supplied task identifier. |
| `worker` | Always `claude-code`. |
| `claude_code.entrypoint` | CLI entrypoint, currently `claude`. |
| `claude_code.flags` | CLI flags passed to Claude Code. |
| `claude_code.prompt` | Objective, working directory, callback URL, and evidence capsule ID. |
| `callback_url` | `${MANUS_BRIDGE_BASE_URL}/api/callback`. |
| `evidence_capsule` | QDP capsule containing SHA-256 and SHA3-256 payload digests. |

## Evidence and QDP Seal

Every consequential operation creates an evidence capsule. The capsule includes the operation type, timestamp, service version, operator reference, patent reference, ORCID, SHA-256 digest, SHA3-256 digest, and combined `qdp_seal`. File payload bodies are redacted in stored evidence and represented by content digest when inline content is supplied.

## Relay Behavior

The bridge first posts to the configured Cloudflare Worker relay. If `MANUS_BRIDGE_DIRECT_HTTP=true`, it also attempts direct HTTPS calls to the selected Brev hostname. Relay failures do not erase local state; the task is recorded as `queued_relay_unverified` or the connection as `selected_relay_unverified` so Manus can inspect and retry without losing the evidence trail.

## Production Notes

Set `MANUS_BRIDGE_KEY` before exposing the service. Keep `/api/callback` protected with the same header unless the relay is explicitly adapted to sign callback payloads. Persist `MANUS_BRIDGE_STATE_PATH` on durable storage if session continuity matters across container restarts. Use a public `MANUS_BRIDGE_BASE_URL` when Manus or Claude Code callbacks must reach the service from outside the host.
