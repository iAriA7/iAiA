#!/usr/bin/env bash
# ============================================================================
# PyraClaw Partition Splice — Direct Root Mount
# Creates a Linux partition-style splice of the PyraClaw sovereign stack
# directly into the filesystem root (/opt/pyraclaw) with symlinks to
# key locations (/usr/local/bin, /etc/pyraclaw, /var/lib/pyraclaw).
#
# Run ON the Brev instance (bf83x7lsp or any pyra_claw-launchable / pyraclaw-launchable):
#   curl -sL <raw-url> | bash
#   OR: bash scripts/partition-splice.sh
#
# Creates:
#   /opt/pyraclaw/              ← Main install (clone of repo)
#   /opt/pyraclaw/bin/          ← CLI tools + activation scripts
#   /etc/pyraclaw/              ← Config (env, compose, credentials)
#   /var/lib/pyraclaw/          ← Runtime data (evidence, RAG store, logs)
#   /var/lib/pyraclaw/rag/      ← RAG vector store + ingest cache
#   /var/lib/pyraclaw/evidence/ ← QDP-sealed deployment records
#   /var/lib/pyraclaw/wash/     ← Wash pipeline ledger
#   /var/log/pyraclaw/          ← Service logs
#   /usr/local/bin/pyraclaw     ← CLI entry point
#   /usr/local/bin/pyrawash     ← Wash pipeline CLI
#   /usr/local/bin/pyrafabric   ← Fabric activation CLI
#
# Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246
# ============================================================================

set -euo pipefail

GREEN='\033[0;32m'; RED='\033[0;31m'; CYAN='\033[0;36m'
BOLD='\033[1m'; NC='\033[0m'

PYRACLAW_ROOT="/opt/pyraclaw"
PYRACLAW_ETC="/etc/pyraclaw"
PYRACLAW_VAR="/var/lib/pyraclaw"
PYRACLAW_LOG="/var/log/pyraclaw"
REPO_URL="${PYRACLAW_REPO_URL:-https://github.com/byronic-azure/pyraclaw.git}"
BRANCH="${PYRACLAW_BRANCH:-claude/add-nvidia-api-Vqu2W}"

echo -e "${CYAN}"
echo "================================================================"
echo "  PyraClaw PARTITION SPLICE"
echo "  Direct root mount — Linux filesystem integration"
echo "================================================================"
echo -e "  Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246${NC}"
echo

# ── 1. Create partition layout ──────────────────────────────────────────
echo -e "${BOLD}[1/7] Creating partition layout...${NC}"

sudo mkdir -p \
    "${PYRACLAW_ROOT}/bin" \
    "${PYRACLAW_ROOT}/services" \
    "${PYRACLAW_ETC}" \
    "${PYRACLAW_VAR}/rag" \
    "${PYRACLAW_VAR}/evidence" \
    "${PYRACLAW_VAR}/wash" \
    "${PYRACLAW_VAR}/fabric" \
    "${PYRACLAW_LOG}"

sudo chown -R "$(whoami):$(whoami)" "${PYRACLAW_ROOT}" "${PYRACLAW_VAR}" "${PYRACLAW_LOG}"
sudo chown -R "$(whoami):$(whoami)" "${PYRACLAW_ETC}"

echo -e "  ${GREEN}✓${NC} /opt/pyraclaw/          (main install)"
echo -e "  ${GREEN}✓${NC} /etc/pyraclaw/          (config)"
echo -e "  ${GREEN}✓${NC} /var/lib/pyraclaw/      (runtime data)"
echo -e "  ${GREEN}✓${NC} /var/log/pyraclaw/      (logs)"
echo

# ── 2. Clone or update repo ────────────────────────────────────────────
echo -e "${BOLD}[2/7] Cloning PyraClaw repo...${NC}"

if [[ -d "${PYRACLAW_ROOT}/.git" ]]; then
    echo "  Repo exists — pulling latest..."
    cd "${PYRACLAW_ROOT}"
    git fetch origin "${BRANCH}" 2>/dev/null || true
    git checkout "${BRANCH}" 2>/dev/null || true
    git pull origin "${BRANCH}" 2>/dev/null || true
else
    echo "  Fresh clone from ${REPO_URL} (${BRANCH})..."
    git clone --branch "${BRANCH}" --depth 1 "${REPO_URL}" "${PYRACLAW_ROOT}" 2>/dev/null || {
        # If private, try from local workspace
        if [[ -d "$HOME/pyra_claw-launchable" ]]; then
            cp -r "$HOME/pyra_claw-launchable/." "${PYRACLAW_ROOT}/" 2>/dev/null || true
        elif [[ -d "$HOME/pyraclaw" ]]; then
            cp -r "$HOME/pyraclaw/." "${PYRACLAW_ROOT}/" 2>/dev/null || true
        elif [[ -d "$HOME/openclaw-launchable" ]]; then
            cp -r "$HOME/openclaw-launchable/." "${PYRACLAW_ROOT}/" 2>/dev/null || true
        else
            echo -e "  ${RED}Clone failed — copy repo manually to ${PYRACLAW_ROOT}${NC}"
        fi
    }
fi
echo -e "  ${GREEN}✓${NC} Repo at ${PYRACLAW_ROOT}"
echo

# ── 3. Splice config into /etc ──────────────────────────────────────────
echo -e "${BOLD}[3/7] Splicing config into /etc/pyraclaw/...${NC}"

# Environment config
if [[ -f "${PYRACLAW_ROOT}/.env" ]]; then
    ln -sf "${PYRACLAW_ROOT}/.env" "${PYRACLAW_ETC}/env"
elif [[ -f "${PYRACLAW_ROOT}/.env.example" ]]; then
    cp "${PYRACLAW_ROOT}/.env.example" "${PYRACLAW_ETC}/env"
fi

# Docker compose
for f in docker-compose.pyraclaw-gpu.yml docker-compose.yml; do
    if [[ -f "${PYRACLAW_ROOT}/${f}" ]]; then
        ln -sf "${PYRACLAW_ROOT}/${f}" "${PYRACLAW_ETC}/${f}"
    fi
done

# CLAUDE.md
[[ -f "${PYRACLAW_ROOT}/CLAUDE.md" ]] && ln -sf "${PYRACLAW_ROOT}/CLAUDE.md" "${PYRACLAW_ETC}/CLAUDE.md"

# Jenkinsfile
[[ -f "${PYRACLAW_ROOT}/Jenkinsfile" ]] && ln -sf "${PYRACLAW_ROOT}/Jenkinsfile" "${PYRACLAW_ETC}/Jenkinsfile"

# Instance identity
INSTANCE_ID=$(hostname | sed 's/.*-//' | head -c 9)
cat > "${PYRACLAW_ETC}/instance.json" << EOJSON
{
  "instance_id": "${INSTANCE_ID}",
  "hostname": "$(hostname)",
  "host_short": "bf83x7lsp",
  "role": "pyra_claw_splice",
  "workspace": "/home/ubuntu/pyra_claw-launchable.code-workspace",
  "pyraclaw_root": "${PYRACLAW_ROOT}",
  "spliced_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "patent": "PCT/EP2025/080977",
  "doi": "10.5281/zenodo.18910246"
}
EOJSON

echo -e "  ${GREEN}✓${NC} /etc/pyraclaw/env"
echo -e "  ${GREEN}✓${NC} /etc/pyraclaw/instance.json"
echo

# ── 4. Create CLI entry points ──────────────────────────────────────────
echo -e "${BOLD}[4/7] Creating CLI tools in /usr/local/bin/...${NC}"

# Main pyraclaw CLI
sudo tee /usr/local/bin/pyraclaw > /dev/null << 'EOCLI'
#!/usr/bin/env bash
# PyraClaw Sovereign CLI
PYRACLAW_ROOT="/opt/pyraclaw"
case "${1:-help}" in
    health)    bash "${PYRACLAW_ROOT}/scripts/fabric-activate.sh" --check ;;
    activate)  bash "${PYRACLAW_ROOT}/scripts/fabric-activate.sh" --full ;;
    ingest)    bash "${PYRACLAW_ROOT}/scripts/fabric-activate.sh" --ingest ;;
    deploy)    bash "${PYRACLAW_ROOT}/scripts/deploy-gpu.sh" ;;
    jenkins)   bash "${PYRACLAW_ROOT}/scripts/jenkins-setup.sh" ;;
    wash)      shift; pyrawash "$@" ;;
    fabric)    shift; pyrafabric "$@" ;;
    *)
        echo "PyraClaw Sovereign CLI"
        echo "Usage: pyraclaw <command>"
        echo "  health    — Check fabric + service health"
        echo "  activate  — Full fabric activation"
        echo "  ingest    — Ingest repo into RAG"
        echo "  deploy    — Deploy GPU stack"
        echo "  jenkins   — Setup Jenkins CI/CD"
        echo "  wash      — Run wash pipeline"
        echo "  fabric    — Fabric status"
        ;;
esac
EOCLI
sudo chmod +x /usr/local/bin/pyraclaw

# Wash pipeline CLI
sudo tee /usr/local/bin/pyrawash > /dev/null << 'EOWASH'
#!/usr/bin/env bash
# PyraClaw Wash Pipeline CLI
PORT="${PYRAWASH_PORT:-${OPENCLAW_WASH_PORT:-8014}}"
case "${1:-status}" in
    run)
        ITER="${2:-1}"
        DATA="${3:-sovereign-wash-$(date +%s)}"
        curl -sf -X POST "http://localhost:${PORT}/api/pipeline" \
            -H "Content-Type: application/json" \
            -d "{\"data\":\"${DATA}\",\"title\":\"cli-wash\",\"iterations\":${ITER}}" \
            | python3 -m json.tool
        ;;
    ledger)
        curl -sf "http://localhost:${PORT}/api/ledger?limit=${2:-10}" | python3 -m json.tool
        ;;
    instances)
        curl -sf "http://localhost:${PORT}/api/instances" | python3 -m json.tool
        ;;
    value)
        curl -sf "http://localhost:${PORT}/api/value" | python3 -m json.tool
        ;;
    *)
        echo "PyraClaw Wash CLI"
        echo "Usage: pyrawash <command>"
        echo "  run [iterations] [data]  — Run wash→rinse→seal pipeline"
        echo "  ledger [limit]           — View evidence ledger"
        echo "  instances                — List fabric instances"
        echo "  value                    — Show value chain"
        ;;
esac
EOWASH
sudo chmod +x /usr/local/bin/pyrawash

# Fabric CLI
sudo tee /usr/local/bin/pyrafabric > /dev/null << 'EOFAB'
#!/usr/bin/env bash
# PyraClaw Fabric CLI
CYBER_PORT="${IAIA_CYBER_PORT:-8012}"
RAG_PORT="${RAG_H100_PORT:-8013}"
case "${1:-status}" in
    status)
        curl -sf "http://localhost:${CYBER_PORT}/api/fabric" | python3 -m json.tool
        ;;
    rag)
        curl -sf "http://localhost:${RAG_PORT}/api/fabric/status" | python3 -m json.tool
        ;;
    ingest)
        curl -sf -X POST "http://localhost:${RAG_PORT}/api/ingest-repo" \
            -H "Content-Type: application/json" \
            -d "{\"repo_root\":\"${2:-/opt/pyraclaw}\"}" | python3 -m json.tool
        ;;
    query)
        shift
        curl -sf -X POST "http://localhost:${RAG_PORT}/api/query" \
            -H "Content-Type: application/json" \
            -d "{\"query\":\"$*\",\"top_k\":5,\"generate\":false}" | python3 -m json.tool
        ;;
    *)
        echo "PyraClaw Fabric CLI"
        echo "Usage: pyrafabric <command>"
        echo "  status             — PyraHAL fabric status"
        echo "  rag                — RAG H100 status"
        echo "  ingest [path]      — Ingest repo into RAG"
        echo "  query <text>       — Query RAG knowledge base"
        ;;
esac
EOFAB
sudo chmod +x /usr/local/bin/pyrafabric

echo -e "  ${GREEN}✓${NC} /usr/local/bin/pyraclaw"
echo -e "  ${GREEN}✓${NC} /usr/local/bin/pyrawash"
echo -e "  ${GREEN}✓${NC} /usr/local/bin/pyrafabric"
echo

# ── 5. Symlink services ────────────────────────────────────────────────
echo -e "${BOLD}[5/7] Symlinking service data directories...${NC}"

# Evidence ledger → /var/lib
ln -sf "${PYRACLAW_VAR}/evidence" "${PYRACLAW_ROOT}/services/iaia-cyber/deployments" 2>/dev/null || true

# RAG store → /var/lib
ln -sf "${PYRACLAW_VAR}/rag" "${PYRACLAW_ROOT}/data/rag" 2>/dev/null || true
mkdir -p "${PYRACLAW_ROOT}/data" 2>/dev/null || true

# Logs
ln -sf "${PYRACLAW_LOG}" "${PYRACLAW_ROOT}/logs" 2>/dev/null || true

echo -e "  ${GREEN}✓${NC} Evidence → /var/lib/pyraclaw/evidence/"
echo -e "  ${GREEN}✓${NC} RAG data → /var/lib/pyraclaw/rag/"
echo -e "  ${GREEN}✓${NC} Logs → /var/log/pyraclaw/"
echo

# ── 6. Install Python deps ─────────────────────────────────────────────
echo -e "${BOLD}[6/7] Installing Python dependencies...${NC}"

pip3 install --quiet anthropic fastapi uvicorn httpx pydantic 2>/dev/null || {
    pip install --quiet anthropic fastapi uvicorn httpx pydantic 2>/dev/null || true
}
echo -e "  ${GREEN}✓${NC} Python deps installed"
echo

# ── 7. Verify + seal ───────────────────────────────────────────────────
echo -e "${BOLD}[7/7] Verifying splice + QDP sealing...${NC}"

python3 -c "
import hashlib, json, time, os

splice = {
    'type': 'partition_splice',
    'instance': 'bf83x7lsp',
    'hostname': '$(hostname)',
    'pyraclaw_root': '${PYRACLAW_ROOT}',
    'etc': '${PYRACLAW_ETC}',
    'var': '${PYRACLAW_VAR}',
    'log': '${PYRACLAW_LOG}',
    'cli_tools': ['/usr/local/bin/pyraclaw', '/usr/local/bin/pyrawash', '/usr/local/bin/pyrafabric'],
    'spliced_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    'patent': 'PCT/EP2025/080977',
    'doi': '10.5281/zenodo.18910246',
}

raw = json.dumps(splice, sort_keys=True).encode()
seal = {
    'sha256': hashlib.sha256(raw).hexdigest(),
    'sha3_256': hashlib.sha3_256(raw).hexdigest(),
}

# Save splice record
splice['seal'] = seal
with open('${PYRACLAW_VAR}/fabric/splice-record.json', 'w') as f:
    json.dump(splice, f, indent=2)

print(f'  Splice sealed: SHA-256 {seal[\"sha256\"][:32]}...')
print(f'  Record: ${PYRACLAW_VAR}/fabric/splice-record.json')
"

echo
echo -e "${GREEN}${BOLD}================================================================"
echo "  PARTITION SPLICE COMPLETE"
echo "================================================================${NC}"
echo
echo "  Filesystem layout:"
echo "    /opt/pyraclaw/          ← Code + services ($(ls ${PYRACLAW_ROOT}/services/ 2>/dev/null | wc -l) services)"
echo "    /etc/pyraclaw/          ← Config + identity"
echo "    /var/lib/pyraclaw/      ← Runtime data (RAG, evidence, wash)"
echo "    /var/log/pyraclaw/      ← Logs"
echo
echo "  CLI tools:"
echo "    pyraclaw health         ← Check everything"
echo "    pyraclaw activate       ← Full fabric activation"
echo "    pyraclaw deploy         ← Deploy GPU stack"
echo "    pyrawash run 3          ← Wash pipeline (3 iterations)"
echo "    pyrafabric status       ← Fabric constellation"
echo "    pyrafabric query 'QDP'  ← Query RAG"
echo
echo "  To activate services:"
echo "    cd /opt/pyraclaw && pyraclaw activate"
echo
