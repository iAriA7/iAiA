#!/bin/bash
# JupyterLab Startup Script — PyraClaw Sovereign AI Runtime
# Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

set -e

echo "======================================================"
echo "  PyraClaw JupyterLab GPU Environment"
echo "  MINTED_GREEN | SURGICAL | GPU-Accelerated"
echo "======================================================"

# Check GPU availability
if command -v nvidia-smi &> /dev/null; then
    echo ""
    echo "GPU Status:"
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
else
    echo "Warning: nvidia-smi not found - running in CPU mode"
fi

# Check Python environment
echo ""
echo "Python Environment:"
python --version
echo "Jupyter: $(jupyter --version 2>&1 | grep 'jupyter core' || echo 'installed')"

# Create required directories
mkdir -p /workspace/data
mkdir -p /workspace/notebooks
mkdir -p /workspace/evidence

# Set permissions
chmod -R 755 /workspace

echo ""
echo "======================================================"
echo "  Starting JupyterLab on http://0.0.0.0:8888"
echo "======================================================"
echo ""

# Start JupyterLab
exec jupyter lab \
    --ip=0.0.0.0 \
    --port=8888 \
    --no-browser \
    --allow-root \
    --NotebookApp.token='' \
    --NotebookApp.password='' \
    --ServerApp.disable_check_xsrf=True
