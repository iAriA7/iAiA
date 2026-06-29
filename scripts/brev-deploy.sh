#!/usr/bin/env bash
# PyraClaw Brev Instance Deploy Script
# Configures NVIDIA API and deploys to Brev GPU instances
# DD7 International GmbH | Patent: PCT/EP2025/080977
set -euo pipefail

GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'
RED='\033[0;31m'; BOLD='\033[1m'; NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_DIR/.env"
BREV_CONFIG="$PROJECT_DIR/.brev/setup.yaml"

log()  { echo -e "${GREEN}[BREV]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
err()  { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }

banner() {
  echo -e "${CYAN}"
  echo "  ╔═══════════════════════════════════════════════════╗"
  echo "  ║      PyraClaw Brev Instance Deployment            ║"
  echo "  ║      GPU-Accelerated Sovereign AI Runtime         ║"
  echo "  ╚═══════════════════════════════════════════════════╝"
  echo -e "${NC}"
}

# Check if .env exists and has NVIDIA API key
check_env() {
  if [[ ! -f "$ENV_FILE" ]]; then
    err ".env file not found. Run: bash scripts/configure.sh"
  fi

  local nvidia_key
  nvidia_key=$(grep "^NVIDIA_API_KEY=" "$ENV_FILE" | cut -d= -f2- || echo "")

  if [[ -z "$nvidia_key" || "$nvidia_key" == "your_nvidia_api_key" ]]; then
    err "NVIDIA API key not configured. Run: bash scripts/configure.sh"
  fi

  local masked="${nvidia_key:0:8}...${nvidia_key: -4}"
  log "NVIDIA API key: $masked"
}

# Display Brev instance profiles
show_profiles() {
  echo ""
  echo -e "${BOLD}Available Brev GPU Profiles:${NC}"
  echo ""
  echo "  1. h100-rag        - H100 80GB  (RAG inference + embedding)"
  echo "  2. a6000-creative  - A6000 48GB (PyraGraphics + visual production)"
  echo "  3. a100-workshop   - A100 80GB  (Agent training + fine-tuning)"
  echo "  4. a4000-power     - A4000 16GB (Development + testing)"
  echo "  5. t4-awareness    - T4 16GB    (Machine awareness + customer AI)"
  echo ""
}

# Deploy instructions
deploy_instructions() {
  echo ""
  echo -e "${BOLD}Deployment Steps:${NC}"
  echo ""
  echo "  1. Upload .env file to your Brev instance:"
  echo "     ${CYAN}scp .env <instance-id>:/opt/pyraclaw/.env${NC}"
  echo ""
  echo "  2. SSH into your Brev instance:"
  echo "     ${CYAN}brev ssh <instance-id>${NC}"
  echo ""
  echo "  3. Deploy PyraClaw with GPU support:"
  echo "     ${CYAN}cd /opt/pyraclaw${NC}"
  echo "     ${CYAN}docker compose -f docker-compose.pyraclaw-gpu.yml up -d --build${NC}"
  echo ""
  echo "  4. Verify services are running:"
  echo "     ${CYAN}docker compose -f docker-compose.pyraclaw-gpu.yml ps${NC}"
  echo ""
  echo "  5. Test NVIDIA API connection:"
  echo "     ${CYAN}curl http://localhost:8010/health${NC}"
  echo ""
  echo -e "${BOLD}Active Brev Instances (from fleet):${NC}"
  echo ""
  echo "  • h8f02ie72 - H100    - enterprise--pyraclaw-rag"
  echo "  • srt1t9ngj - A6000   - cyberclaw-gpu"
  echo "  • 84m1nha3  - A4000   - pyraclaw-power"
  echo ""
}

# Main
main() {
  banner
  check_env
  show_profiles
  deploy_instructions

  echo ""
  log "NVIDIA API configured and ready for Brev deployment"
  log "Configuration file: .brev/setup.yaml"
  echo ""
}

main "$@"
