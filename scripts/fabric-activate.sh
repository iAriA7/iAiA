#!/usr/bin/env bash
# ============================================================================
# PyraClaw + NemoClaw Fabric Activation
# Activates all compute: GPUs, CPUs, RAG server, wash pipeline
# Connects: H100 Jupyter + NemoClaw orchestrators + PyraClaw/PyraClaw wash sources (OpenClaw legacy rebranded)
#
# Usage:
#   bash scripts/fabric-activate.sh          # Full activation
#   bash scripts/fabric-activate.sh --check  # Health check only
#   bash scripts/fabric-activate.sh --ingest # Activate + ingest repo
#
# Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246
# ============================================================================

set -euo pipefail

# ── Colors ──────────────────────────────────────────────────────────────
GREEN='\033[0;32m'; RED='\033[0;31m'; CYAN='\033[0;36m'
YELLOW='\033[1;33m'; NC='\033[0m'; BOLD='\033[1m'

# ── Fabric Topology ────────────────────────────────────────────────────
declare -A INSTANCES=(
    [h100-jupyter]="https://jupyter0-h8f02ie72.brevlab.com"
    [nemoclaw-primary]="https://code-server0-c9wxiilip.brevlab.com"
    [openclaw-jvcae818c]="https://code-server0-jvcae818c.brevlab.com"
    [openclaw-vs4828nq4]="https://code-server0-vs4828nq4.brevlab.com"
    [pyra_claw]="https://hermes-dashboard-yt1an7ov9.brevlab.com/sessions"  # Hermes Dashboard absorbed & rebranded as PyraIsosceles control plane / pyra_code sessions
    [bridge]="https://pyraclaw-agent.dd7agents.workers.dev"
)

declare -A SERVICES=(
    [freedom-engine]=8001
    [rsfs-core]=8006
    [evidence-ledger]=8009
    [nvidia-api]=8010
    [customer-assistant]=8011
    [iaia-cyber]=8012
    [rag-h100]=8013
    [openclaw-wash]=8014
    [neural-mesh]=9044
    [frequency-engine]=9045
    [cortex-mapper]=9046
    [lorawan-bridge]=9047
    [fractal-forge]=9048
    [frontend]=3000
)

GPU_FABRIC=(
    "NVIDIA H100 PCIe|81559 MiB|GPU 0|inference"
    "NVIDIA A100-SXM4-40GB|40960 MiB|GPU 1|embedding"
)

# ── Functions ──────────────────────────────────────────────────────────

banner() {
    echo -e "${CYAN}"
    echo "================================================================"
    echo "  PyraClaw + NemoClaw FABRIC ACTIVATION"
    echo "  Sovereign AI Runtime | ${1:-Full Deploy}"
    echo "================================================================"
    echo -e "  Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246"
    echo -e "  PHI=0.77 | ORCID: 0009-0001-9561-5483"
    echo -e "================================================================${NC}"
    echo
}

check_instance() {
    local name=$1 url=$2
    local status
    status=$(curl -sf --max-time 5 -o /dev/null -w '%{http_code}' "$url" 2>/dev/null || echo "DOWN")
    if [[ "$status" == "200" || "$status" == "302" || "$status" == "301" ]]; then
        echo -e "  ${GREEN}✓${NC} ${name}: ${GREEN}LIVE${NC} (${status})"
        return 0
    else
        echo -e "  ${RED}✗${NC} ${name}: ${RED}${status}${NC}"
        return 1
    fi
}

check_service() {
    local name=$1 port=$2
    local result
    result=$(curl -sf --max-time 3 "http://localhost:${port}/health" 2>/dev/null \
        | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','unknown'))" 2>/dev/null \
        || echo "UNREACHABLE")
    if [[ "$result" == "healthy" ]]; then
        echo -e "  ${GREEN}✓${NC} ${name}:${port} = ${GREEN}healthy${NC}"
        return 0
    else
        echo -e "  ${RED}✗${NC} ${name}:${port} = ${RED}${result}${NC}"
        return 1
    fi
}

discover_gpus() {
    echo -e "${BOLD}GPU Fabric:${NC}"
    if command -v nvidia-smi &>/dev/null; then
        nvidia-smi --query-gpu=index,name,memory.total,utilization.gpu,temperature.gpu \
            --format=csv,noheader 2>/dev/null | while IFS=, read -r idx name mem util temp; do
            echo -e "  ${GREEN}✓${NC} GPU ${idx}: ${name} | ${mem} | ${util} util | ${temp}"
        done
    else
        echo "  (nvidia-smi not available — GPU info from PyraHAL topology)"
        for gpu in "${GPU_FABRIC[@]}"; do
            IFS='|' read -r name mem idx role <<< "$gpu"
            echo -e "  ${CYAN}○${NC} ${idx}: ${name} | ${mem} | role: ${role}"
        done
    fi
    echo
}

discover_cpu() {
    echo -e "${BOLD}CPU:${NC}"
    local cores model ram
    cores=$(nproc 2>/dev/null || echo "unknown")
    model=$(lscpu 2>/dev/null | grep 'Model name' | sed 's/.*:\s*//' || echo "unknown")
    ram=$(free -g 2>/dev/null | awk '/Mem:/{print $2}' || echo "unknown")
    echo -e "  ${GREEN}✓${NC} ${model}"
    echo -e "  ${GREEN}✓${NC} Cores: ${cores} | RAM: ${ram} GB"
    echo
}

probe_fabric() {
    echo -e "${BOLD}Fabric Instances:${NC}"
    local live=0 total=${#INSTANCES[@]}
    for name in "${!INSTANCES[@]}"; do
        check_instance "$name" "${INSTANCES[$name]}" && ((live++)) || true
    done
    echo -e "  → ${live}/${total} instances reachable"
    echo
}

check_services() {
    echo -e "${BOLD}Local Services:${NC}"
    local healthy=0 total=${#SERVICES[@]}
    for name in "${!SERVICES[@]}"; do
        check_service "$name" "${SERVICES[$name]}" && ((healthy++)) || true
    done
    echo -e "  → ${healthy}/${total} services healthy"
    echo
}

deploy_stack() {
    echo -e "${BOLD}Deploying PyraClaw Stack...${NC}"
    local compose_file="docker-compose.pyraclaw-gpu.yml"

    if [[ ! -f "$compose_file" ]]; then
        compose_file="docker-compose.yml"
    fi

    if command -v docker &>/dev/null; then
        echo "  Using: ${compose_file}"
        docker compose -f "$compose_file" up -d --build 2>&1 | tail -5
        echo "  Waiting 15s for services..."
        sleep 15
    else
        echo -e "  ${YELLOW}Docker not available — starting services directly${NC}"
        for name in rag-h100 pyrawash openclaw-wash iaia-cyber; do
            local port=${SERVICES[$name]}
            echo "  Starting ${name} on port ${port}..."
            PYTHONPATH="services/${name}/src" \
                python3 -m uvicorn main:app --host 0.0.0.0 --port "$port" --workers 1 &
        done
        sleep 5
    fi
    echo
}

ingest_repo() {
    echo -e "${BOLD}Ingesting PyraClaw into RAG...${NC}"
    local rag_port=${SERVICES[rag-h100]}
    local result
    result=$(curl -sf --max-time 120 -X POST "http://localhost:${rag_port}/api/ingest-repo" \
        -H "Content-Type: application/json" \
        -d '{"repo_root": "/repo"}' 2>/dev/null || echo '{"error": "ingest failed"}')

    echo "$result" | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    s = d.get('stats', {})
    r = d.get('rag_loaded', {})
    print(f'  Files: {s.get(\"files_ingested\",0)} | Chunks: {s.get(\"chunks_created\",0)}')
    print(f'  Concepts: {s.get(\"concepts_extracted\",0)} | Bytes: {s.get(\"total_bytes\",0):,}')
    print(f'  RAG: {r.get(\"documents\",0)} docs, {r.get(\"chunks_in_store\",0)} chunks')
    print(f'  Ready: {r.get(\"ready_for_query\",False)}')
except:
    print('  Ingest: waiting for service...')
" 2>/dev/null || echo "  Ingest skipped"
    echo
}

run_wash() {
    echo -e "${BOLD}Running Sovereign Wash Pipeline...${NC}"
    local wash_port=${SERVICES[pyrawash]:-${SERVICES[openclaw-wash]:-8014}}
    curl -sf --max-time 30 -X POST "http://localhost:${wash_port}/api/pipeline" \
        -H "Content-Type: application/json" \
        -d '{"data":"fabric-activation","title":"fabric-activate","iterations":2}' \
        | python3 -c "
import sys, json
d = json.load(sys.stdin)
print(f'  Pipeline: {d.get(\"pipeline\",\"\")}')
print(f'  Gate: {d.get(\"final_gate\",\"\")} | C-score: {d.get(\"final_c_score\",0)}')
print(f'  DOI: {d.get(\"final_doi\",\"\")}')
" 2>/dev/null || echo "  Wash pipeline: waiting for service..."
    echo
}

seal_deployment() {
    echo -e "${BOLD}QDP Sealing Deployment...${NC}"
    python3 -c "
import hashlib, json, time
evidence = {
    'event': 'fabric-activation',
    'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    'patent': 'PCT/EP2025/080977',
    'doi': '10.5281/zenodo.18910246',
    'phi': 0.77,
}
raw = json.dumps(evidence, sort_keys=True).encode()
print(f'  SHA-256:  {hashlib.sha256(raw).hexdigest()[:40]}...')
print(f'  SHA3-256: {hashlib.sha3_256(raw).hexdigest()[:40]}...')
"
    echo
}

# ── Main ───────────────────────────────────────────────────────────────

MODE="${1:---full}"

case "$MODE" in
    --check)
        banner "Health Check"
        discover_gpus
        discover_cpu
        probe_fabric
        check_services
        ;;
    --ingest)
        banner "Ingest + Activate"
        discover_gpus
        discover_cpu
        probe_fabric
        deploy_stack
        check_services
        ingest_repo
        seal_deployment
        ;;
    *)
        banner "Full Activation"
        discover_gpus
        discover_cpu
        probe_fabric
        deploy_stack
        check_services
        ingest_repo
        run_wash
        seal_deployment
        echo -e "${GREEN}${BOLD}=== FABRIC ACTIVATED ===${NC}"
        ;;
esac
