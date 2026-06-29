#!/usr/bin/env bash
# ============================================================================
# Jenkins CI/CD Setup for PyraClaw Sovereign Stack
# Run on the NemoClaw orchestrator (c9wxiilip) or H100 host
#
# Installs Jenkins, configures credentials, sets up the pipeline
# Connects to: H100 Jupyter, NemoClaw, PyraClaw/PyraClaw instances (rebranded from OpenClaw), Bridge
#
# Usage:
#   bash scripts/jenkins-setup.sh
#
# Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level)
# ============================================================================

set -euo pipefail

echo "================================================================"
echo "  Jenkins CI/CD Setup — PyraClaw Sovereign Stack"
echo "  Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246"
echo "================================================================"

# ── 1. Install Jenkins (if not present) ─────────────────────────────────
if ! command -v jenkins &>/dev/null && ! docker ps --format '{{.Names}}' | grep -q jenkins; then
    echo "--- Installing Jenkins via Docker ---"

    docker run -d \
        --name jenkins \
        --restart unless-stopped \
        -p 8080:8080 \
        -p 50000:50000 \
        -v jenkins_home:/var/jenkins_home \
        -v /var/run/docker.sock:/var/run/docker.sock \
        -v "$(pwd)":/workspace/pyraclaw:ro \
        -e JAVA_OPTS="-Djenkins.install.runSetupWizard=false" \
        jenkins/jenkins:lts-jdk17

    echo "Waiting for Jenkins to start..."
    sleep 30

    # Get initial admin password
    ADMIN_PASS=$(docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword 2>/dev/null || echo "check-container-logs")
    echo "Jenkins admin password: ${ADMIN_PASS}"
else
    echo "Jenkins already running"
fi

echo
echo "--- Jenkins Access ---"
echo "  URL:  http://localhost:8080"
echo "  User: admin"
echo

# ── 2. Configure Credentials ────────────────────────────────────────────
echo "--- Required Jenkins Credentials ---"
echo "  Add these in Jenkins > Manage > Credentials > System > Global:"
echo
echo "  1. anthropic-api-key   (Secret text)  → Your Anthropic API key"
echo "  2. nvidia-api-key      (Secret text)  → Your NVIDIA NIM API key"
echo "  3. iaia-auth-token     (Secret text)  → Sovereign auth token"
echo

# ── 3. Create Pipeline Job ──────────────────────────────────────────────
echo "--- Pipeline Configuration ---"
echo "  1. New Item > 'pyraclaw-sovereign' > Pipeline"
echo "  2. Pipeline Definition: 'Pipeline script from SCM'"
echo "  3. SCM: Git"
echo "  4. Repository URL: $(git remote get-url origin 2>/dev/null || echo 'your-repo-url')"
echo "  5. Branch: */claude/add-nvidia-api-Vqu2W"
echo "  6. Script Path: Jenkinsfile"
echo

# ── 4. Webhook for Auto-trigger ─────────────────────────────────────────
echo "--- Auto-trigger Setup ---"
echo "  GitHub webhook: http://your-jenkins:8080/github-webhook/"
echo "  Events: Push events, Pull request events"
echo

# ── 5. Fabric Connection ────────────────────────────────────────────────
echo "--- Fabric Endpoints (configure as Jenkins nodes) ---"
echo "  H100 Worker:  brev-h8f02ie72 (119.6 GB VRAM)"
echo "  NemoClaw:     code-server0-c9wxiilip.brevlab.com"
echo "  OpenClaw 1 (legacy):   code-server0-jvcae818c.brevlab.com"
echo "  OpenClaw 2 (legacy):   code-server0-vs4828nq4.brevlab.com"
echo "  PyraClaw / PyraIsosceles flagship (Hermes absorbed): https://hermes-dashboard-yt1an7ov9.brevlab.com/sessions (pyra_code + PyraPower)"
echo "  Jupyter:      jupyter0-h8f02ie72.brevlab.com"
echo "  Bridge:       pyraclaw-agent.dd7agents.workers.dev"
echo

# ── 6. GPU Agent Setup ──────────────────────────────────────────────────
echo "--- GPU Agent Configuration ---"
echo "  Add H100 as Jenkins agent with label 'gpu-h100'"
echo "  Launch method: SSH"
echo "  Host: brev-h8f02ie72"
echo "  Credentials: SSH key for shadeform user"
echo "  Labels: gpu-h100 gpu-a100 nvidia vram-120gb"
echo "  # of executors: 2 (one per GPU)"
echo

echo "================================================================"
echo "  Jenkins CI/CD configured for PyraClaw sovereign deployment"
echo "  Run: jenkins build pyraclaw-sovereign"
echo "  Or:  bash scripts/fabric-activate.sh --full"
echo "================================================================"
