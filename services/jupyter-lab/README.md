# PyraClaw JupyterLab GPU Environment

**MINTED_GREEN | SURGICAL | GPU-Accelerated Notebooks**

Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

## Overview

GPU-accelerated JupyterLab environment for PyraClaw Sovereign AI Runtime. Provides:
- NVIDIA CUDA 12.3.1 with cuDNN 9
- Full PyraClaw library integration
- GPU-enabled ML frameworks (PyTorch, TensorFlow, JAX)
- Google Cloud Vertex AI integration
- Qdrant & vector store connectivity

## Quick Start

### Build and Run with Docker Compose

```bash
# From project root
docker compose -f docker-compose.pyraclaw-gpu.yml up -d jupyter-lab
```

### Access JupyterLab

Open browser to: `http://localhost:8888`

The service runs without authentication by default (for development). For production, configure authentication via environment variables.

## GPU Support

The container has access to all available NVIDIA GPUs on the host system:

```python
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"GPU count: {torch.cuda.device_count()}")
```

## Available Notebooks

- `PyraClaw_Freedom_Engine.ipynb` - Freedom Engine with 7 axioms, QDP sealing, and Sovereign Guard
- `pyrahal-multicompute-hub.ipynb` - Multi-compute hub configuration

## Environment Variables

Key environment variables (set in `.env` file):

- `NVIDIA_API_KEY` - NVIDIA API key for inference
- `GOOGLE_CLOUD_PROJECT` - Google Cloud project ID (e.g., `iaia-457300`)
- `GOOGLE_CLOUD_REGION` - GCP region (e.g., `europe-west2`)
- `PYRACLAW_BRIDGE_URL` - PyraClaw agent bridge URL

## Volumes

- `/workspace/notebooks` - Mounted from `./notebooks` (notebooks storage)
- `/workspace/lib` - Mounted from `./lib` (PyraClaw libraries)
- `/workspace/services/security` - Mounted from `./services/security` (security modules)
- `/workspace/data` - Persistent volume for data storage

## Python Path

The following paths are automatically added to `PYTHONPATH`:
- `/workspace`
- `/workspace/lib`
- `/workspace/services/security/src`

This allows direct imports:
```python
from sovereign_guard import SovereignGuard
from qdp_hasher import QDPHasher
```

## Health Check

The service includes a health check endpoint at `http://localhost:8888/api`

## Network

The service is attached to the `pyraclaw-mesh` network (172.44.0.0/16) with static IP `172.44.7.1`

## Memory & Resources

- Memory limit: 16GB
- GPU: All available NVIDIA GPUs
- Runtime: nvidia

## Building Manually

```bash
cd services/jupyter-lab
docker build -t pyraclaw/jupyter-lab:latest .
```

## Compliance

All operations within JupyterLab notebooks should use:
- **QDP 4-Layer Sealing** for evidence records
- **Sovereign Guard** for compliance enforcement
- **RSFS 8-Dimension** scoring when applicable

---

**DD7 International GmbH | MINTED_GREEN | SURGICAL**
