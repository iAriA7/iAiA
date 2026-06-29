#!/usr/bin/env bash
# PyraClaw Brev Environment Provisioning Script
# Environment: 40g7ulmt2 (access-control-env)
# Organization: org-37L5GKY1mkuxGDVvutsugq3Kix1
# Patent: PCT/EP2025/080977 | US 19/541,276

set -euo pipefail

# ══════════════════════════════════════════════════════════════════════════
#  CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════

ENVIRONMENT_ID="40g7ulmt2"
ENVIRONMENT_NAME="access-control-env"
BREV_ORG="org-37L5GKY1mkuxGDVvutsugq3Kix1"
SOVEREIGN_ORCID="0009-0001-9561-5483"
PYRACLAW_ROOT="${PYRACLAW_REPO_ROOT:-/opt/pyraclaw}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ══════════════════════════════════════════════════════════════════════════
#  LOGGING
# ══════════════════════════════════════════════════════════════════════════

log_info() {
    echo -e "${BLUE}[INFO]${NC} $*"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $*"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*"
}

# ══════════════════════════════════════════════════════════════════════════
#  PREFLIGHT CHECKS
# ══════════════════════════════════════════════════════════════════════════

preflight_checks() {
    log_info "Running preflight checks..."

    # Check if running on correct environment
    if [ -n "${BREV_ENVIRONMENT_ID:-}" ] && [ "$BREV_ENVIRONMENT_ID" != "$ENVIRONMENT_ID" ]; then
        log_error "This script is for environment $ENVIRONMENT_ID but running on $BREV_ENVIRONMENT_ID"
        exit 1
    fi

    # Check for required commands
    for cmd in docker git python3 curl; do
        if ! command -v "$cmd" &> /dev/null; then
            log_error "Required command not found: $cmd"
            exit 1
        fi
    done

    # Check GPU availability
    if command -v nvidia-smi &> /dev/null; then
        log_success "NVIDIA GPU detected"
        nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
    else
        log_warning "nvidia-smi not found - GPU access may not be available"
    fi

    log_success "Preflight checks complete"
}

# ══════════════════════════════════════════════════════════════════════════
#  SYSTEM SETUP
# ══════════════════════════════════════════════════════════════════════════

setup_system_packages() {
    log_info "Installing system packages..."

    apt-get update -qq
    apt-get install -y -qq \
        docker.io \
        docker-compose-plugin \
        curl \
        git \
        python3-pip \
        python3-venv \
        build-essential \
        libssl-dev \
        libffi-dev \
        python3-dev

    log_success "System packages installed"
}

setup_python_packages() {
    log_info "Installing Python packages..."

    pip3 install --quiet --upgrade pip
    pip3 install --quiet \
        anthropic \
        fastapi \
        uvicorn \
        httpx \
        pydantic \
        prometheus-client \
        pyyaml

    log_success "Python packages installed"
}

# ══════════════════════════════════════════════════════════════════════════
#  PYRACLAW DEPLOYMENT
# ══════════════════════════════════════════════════════════════════════════

clone_pyraclaw() {
    log_info "Cloning PyraClaw repository..."

    if [ -d "$PYRACLAW_ROOT" ]; then
        log_info "Repository already exists at $PYRACLAW_ROOT, pulling latest..."
        cd "$PYRACLAW_ROOT"
        git pull
    else
        log_info "Cloning to $PYRACLAW_ROOT..."
        git clone https://github.com/tritathadore/pyraclaw.git "$PYRACLAW_ROOT"
        cd "$PYRACLAW_ROOT"
    fi

    log_success "PyraClaw repository ready"
}

setup_environment_file() {
    log_info "Setting up environment configuration..."

    cd "$PYRACLAW_ROOT"

    if [ ! -f .env ]; then
        cp .env.example .env

        # Set environment-specific variables
        cat >> .env <<EOF

# Brev Environment Configuration
BREV_ENVIRONMENT_ID=$ENVIRONMENT_ID
BREV_ENVIRONMENT_NAME=$ENVIRONMENT_NAME
BREV_ORG=$BREV_ORG
SOVEREIGN_ORCID=$SOVEREIGN_ORCID

# Access Control
IAIA_HAT_MODE=white
IAIA_PHASE=1
ACCESS_CONTROL_ENABLED=true
PORT_GUARD_ENABLED=true
QDP_SEALING=mandatory

# Compliance
EU_AI_ACT_ENABLED=true
SOC2_ENABLED=true
GDPR_ENABLED=true
ISO_27001_ENABLED=true
EOF

        log_success "Environment file configured"
    else
        log_info "Environment file already exists, skipping..."
    fi
}

# ══════════════════════════════════════════════════════════════════════════
#  SECURITY SETUP
# ══════════════════════════════════════════════════════════════════════════

setup_sovereign_guard() {
    log_info "Setting up Sovereign Guard..."

    cd "$PYRACLAW_ROOT"

    # Generate secure secret for Port Guard if not exists
    if ! grep -q "PORT_GUARD_SECRET" .env; then
        PORT_GUARD_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
        echo "PORT_GUARD_SECRET=$PORT_GUARD_SECRET" >> .env
        log_success "Port Guard secret generated"
    fi

    # Ensure security services are enabled
    log_info "Sovereign Guard and Port Guard will be started with Docker Compose"
}

setup_firewall_rules() {
    log_info "Configuring firewall rules..."

    # Note: On Brev, firewall rules are managed through the platform
    # This is a placeholder for documentation

    log_info "Protected ports (configured in Brev console):"
    log_info "  - 7777  (portboss C&C)"
    log_info "  - 8888  (jupyter)"
    log_info "  - 9090  (sovereign-guard)"
    log_info "  - 19000-19002 (nemoclaw GPU inference)"

    log_warning "Configure these ports in Brev console: https://brev.nvidia.com/org/$BREV_ORG/environments/$ENVIRONMENT_ID"
}

# ══════════════════════════════════════════════════════════════════════════
#  DOCKER DEPLOYMENT
# ══════════════════════════════════════════════════════════════════════════

deploy_services() {
    log_info "Deploying PyraClaw services..."

    cd "$PYRACLAW_ROOT"

    # Check if GPU is available
    if command -v nvidia-smi &> /dev/null; then
        log_info "Deploying with GPU support..."
        docker compose -f docker-compose.pyraclaw-gpu.yml up -d --build
    else
        log_info "Deploying CPU-only configuration..."
        docker compose up -d --build
    fi

    log_success "Services deployed"
}

verify_deployment() {
    log_info "Verifying deployment..."

    cd "$PYRACLAW_ROOT"

    sleep 10  # Give services time to start

    # Check health endpoints
    local services=(
        "sovereign-guard:9090"
        "port-guard:7777"
    )

    for service in "${services[@]}"; do
        IFS=':' read -r name port <<< "$service"
        if curl -s -f "http://localhost:$port/health" > /dev/null; then
            log_success "$name is healthy on port $port"
        else
            log_warning "$name on port $port is not responding yet"
        fi
    done

    log_info "Deployment verification complete"
}

# ══════════════════════════════════════════════════════════════════════════
#  COMPLIANCE AUDIT
# ══════════════════════════════════════════════════════════════════════════

run_compliance_audit() {
    log_info "Running initial compliance audit..."

    sleep 5  # Ensure services are ready

    if curl -s -f http://localhost:9090/api/guard/compliance-audit > /tmp/compliance-audit.json; then
        log_success "Compliance audit completed"
        log_info "Audit report saved to /tmp/compliance-audit.json"

        # Display summary
        python3 -c "
import json
with open('/tmp/compliance-audit.json') as f:
    audit = json.load(f)
    print(f\"Overall Status: {audit.get('overall_status', 'UNKNOWN')}\")
    print(f\"Frameworks: {len(audit.get('frameworks', {}))}\")
    print(f\"SOC2 Criteria: {len(audit.get('soc2_criteria', {}))}\")
    print(f\"GDPR Controls: {len(audit.get('gdpr_controls', {}))}\")
    print(f\"EU AI Act Requirements: {len(audit.get('eu_ai_act', {}))}\")
"
    else
        log_warning "Compliance audit endpoint not ready yet"
    fi
}

# ══════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════

main() {
    log_info "PyraClaw Brev Environment Provisioning"
    log_info "Environment: $ENVIRONMENT_ID ($ENVIRONMENT_NAME)"
    log_info "Organization: $BREV_ORG"
    log_info "Sovereign Owner ORCID: $SOVEREIGN_ORCID"
    echo ""

    preflight_checks
    echo ""

    setup_system_packages
    setup_python_packages
    echo ""

    clone_pyraclaw
    setup_environment_file
    echo ""

    setup_sovereign_guard
    setup_firewall_rules
    echo ""

    deploy_services
    verify_deployment
    echo ""

    run_compliance_audit
    echo ""

    log_success "═══════════════════════════════════════════════════════════"
    log_success "PyraClaw Access Control Environment Provisioning Complete!"
    log_success "═══════════════════════════════════════════════════════════"
    echo ""
    log_info "Next steps:"
    log_info "1. Configure port access in Brev console:"
    log_info "   https://brev.nvidia.com/org/$BREV_ORG/environments/$ENVIRONMENT_ID"
    echo ""
    log_info "2. Access Mission Control dashboard:"
    log_info "   http://localhost:3000"
    echo ""
    log_info "3. View Sovereign Guard status:"
    log_info "   curl http://localhost:9090/health"
    echo ""
    log_info "4. View compliance audit:"
    log_info "   curl http://localhost:9090/api/guard/compliance-audit"
    echo ""
    log_info "Access Control Policy: $PYRACLAW_ROOT/.brev/ACCESS_CONTROL_POLICY.md"
}

# Run main function
main "$@"
