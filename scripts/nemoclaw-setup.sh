#!/usr/bin/env bash
# ============================================================================
# NemoClaw Exact Setup — Brev NVIDIA Instance Configuration
# Replicates the nemoclaw-864b71 (c9wxiilip) orchestrator setup
#
# The NemoClaw is the TOP ORCHESTRATION LAYER that sits above all
# other instances and makes them COMPETE on speed, accuracy, neatness
# with a reward system for incentive.
#
# Run: brev create nemoclaw-master --gpu "n2d-standard-4"
# Then: brev shell nemoclaw-master
# Then: bash scripts/nemoclaw-setup.sh
#
# Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | DOI: 10.5281/zenodo.18910246
# ============================================================================
set -euo pipefail

echo "================================================================"
echo "  NemoClaw Orchestrator Setup — Top Layer Above All"
echo "  Makes all instances COMPETE: speed, accuracy, neatness"
echo "================================================================"

# 1. System packages
sudo apt-get update -qq
sudo apt-get install -y -qq git curl python3-pip python3-venv jq

# 2. Python environment
python3 -m venv ~/.nemoclaw-env
source ~/.nemoclaw-env/bin/activate
pip install --quiet anthropic fastapi uvicorn httpx pydantic

# 3. Clone PyraClaw
git clone -b claude/add-nvidia-api-Vqu2W https://github.com/iAriA7/pyraclaw.git /opt/pyraclaw 2>/dev/null || {
    cd /opt/pyraclaw && git pull origin claude/add-nvidia-api-Vqu2W
}

# 4. Workspace setup (matches c9wxiilip exactly)
mkdir -p ~/.local
cat > ~/.local/nemoclaw-plugin.code-workspace << 'EOF'
{
    "folders": [
        {"path": "/opt/pyraclaw", "name": "PyraClaw Sovereign"},
        {"path": "/opt/pyraclaw/services", "name": "Services (24)"},
        {"path": "/opt/pyraclaw/lib", "name": "Core Libraries"},
        {"path": "/opt/pyraclaw/web", "name": "Dashboard"}
    ],
    "settings": {
        "python.defaultInterpreterPath": "~/.nemoclaw-env/bin/python3",
        "terminal.integrated.defaultProfile.linux": "bash"
    }
}
EOF

# 5. Start core services
cd /opt/pyraclaw
PYTHONPATH=services/openclaw-wash/src python3 -m uvicorn main:app --host 0.0.0.0 --port 8014 &
# PyraClaw rebrand: also expose as pyrawash for new launchables
PYTHONPATH=services/openclaw-wash/src python3 -m uvicorn main:app --host 0.0.0.0 --port 8015 &  # pyrawash alias
PYTHONPATH=services/iaia-cyber/src python3 -m uvicorn main:app --host 0.0.0.0 --port 8012 &
PYTHONPATH=services/tolpi/src python3 -m uvicorn main:app --host 0.0.0.0 --port 8021 &
PYTHONPATH=services/iaria-7/src python3 -m uvicorn main:app --host 0.0.0.0 --port 8023 &

sleep 3
echo "Services started: wash(8014), iaia-cyber(8012), tolpi(8021), iaria-7(8023)"
echo "NemoClaw orchestrator READY"
