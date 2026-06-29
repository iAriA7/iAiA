"""
PyraHAL Integration — Hardware Abstraction Layer Client
Connects iAiA 2 Cyber Specialist to the sovereign compute fabric.

Fabric topology (from notebook capture 2026-04-07):
  brev-h8f02ie72 (worker):
    GPU 0: NVIDIA H100 PCIe     | 81559 MiB | ~80 GB VRAM
    GPU 1: NVIDIA A100-SXM4-40GB | 40960 MiB | ~40 GB VRAM
    CPU:   AMD EPYC 9554 64-Core | 28 cores  | 177 GB RAM
    OS:    Linux 6.8.0-90-generic | Python 3.12.13
  nemoclaw-primary (orchestrator): c9wxiilip — CPU-only
  nemoclaw-new (orchestrator):     wmdrrc1do — CPU-only
  colab-a100 (worker):             Google Colab — A100 40 GB
  nemoclaw (orchestrator):         34.100.152.147 (GCP Mumbai)

Total fabric VRAM: 119.6 GB across H100 + A100
Bridge: https://pyraclaw-agent.dd7agents.workers.dev
DOI: 10.5281/zenodo.18910246

DD7 International GmbH | Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level)
"""

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import httpx

# ── Fabric Constants (from H100 notebook output) ────────────────────────
PHI = 0.77
DOI = "10.5281/zenodo.18910246"
HAL_SEAL = "d4ab3edea42b26110dda648566aba20a"

FABRIC_TOPOLOGY = {
    "h100-rag": {
        "host": "brev-h8f02ie72",
        "instance": "brev-h8f02ie72",
        "role": "worker",
        "gpus": [
            {"name": "NVIDIA H100 PCIe", "vram_mb": 81559, "index": 0},
            {"name": "NVIDIA A100-SXM4-40GB", "vram_mb": 40960, "index": 1},
        ],
        "cpu": "AMD EPYC 9554 64-Core Processor",
        "cpu_cores": 28,
        "ram_gb": 177.0,
        "os": "Linux 6.8.0-90-generic",
        "jupyter": "https://jupyter0-h8f02ie72.brevlab.com",
        "total_vram_gb": 119.6,
    },
    "nemoclaw-primary": {
        "host": "c9wxiilip",
        "role": "orchestrator",
        "gpus": [],
        "code_server": "https://code-server0-c9wxiilip.brevlab.com",
    },
    "nemoclaw-new": {
        "host": "wmdrrc1do",
        "role": "orchestrator",
        "gpus": [],
        "code_server": "https://code-server0-wmdrrc1do.brevlab.com",
    },
    "openclaw-9euiia2c0": {
        "host": "9euiia2c0",
        "role": "wash_source",
        "gpus": [],
        "code_server": "https://code-server0-9euiia2c0.brevlab.com",
        "workspace": "/home/ubuntu/pyra_claw-launchable.code-workspace",
        "captured": "2026-04-07T06:21:34Z",
    },
    "openclaw-jvcae818c": {
        "host": "jvcae818c",
        "role": "wash_source",
        "gpus": [],
        "code_server": "https://code-server0-jvcae818c.brevlab.com",
        "workspace": "/home/ubuntu/pyra_claw-launchable.code-workspace",
        "brev_env": "jvcae818c",
        "brev_org": "org-37L5GKY1mkuxGDVvutsugq3Kix1",
        "captured": "2026-04-07T06:38:56Z",
    },
    "openclaw-vs4828nq4": {
        "host": "vs4828nq4",
        "role": "wash_source",
        "gpus": [],
        "code_server": "https://code-server0-vs4828nq4.brevlab.com",
        "workspace": "/home/ubuntu/pyra_claw-launchable.code-workspace",
        "captured": "2026-04-07T06:44:12Z",
    },
    "openclaw-bf83x7lsp": {
        "host": "bf83x7lsp",
        "role": "wash_splice",
        "gpus": [],
        "code_server": "https://code-server0-bf83x7lsp.brevlab.com",
        "workspace": "/home/ubuntu/pyra_claw-launchable.code-workspace",
        "captured": "2026-04-07T08:07:03Z",
        "partition": "/opt/pyraclaw",
    },
    "brev-zamp5nn35": {
        "host": "zamp5nn35",
        "role": "wash_onboard",
        "gpus": [],
        "brev_env": "zamp5nn35",
        "brev_org": "org-37L5GKY1mkuxGDVvutsugq3Kix1",
        "brev_url": "https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/zamp5nn35",
        "captured": "2026-04-07T08:10:52Z",
    },
    "brev-ikjroxhh8": {
        "host": "ikjroxhh8",
        "role": "wash_onboard",
        "gpus": [],
        "brev_env": "ikjroxhh8",
        "brev_org": "org-37L5GKY1mkuxGDVvutsugq3Kix1",
        "brev_url": "https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/ikjroxhh8",
        "captured": "2026-04-07T08:22:33Z",
    },
    "brev-h8mokoown": {
        "host": "h8mokoown",
        "role": "cuda_q_compute",
        "gpus": [],
        "brev_env": "h8mokoown",
        "brev_org": "org-37L5GKY1mkuxGDVvutsugq3Kix1",
        "brev_url": "https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/h8mokoown",
        "captured": "2026-04-07T08:31:23Z",
        "capabilities": ["CUDA-Q", "cuQuantum", "hybrid_classical_quantum"],
        "doi": "10.5281/zenodo.pyraclaw-cudaq-h8mokoown",
    },
    "brev-w4bk0yrmp": {
        "host": "w4bk0yrmp",
        "role": "agent_workshop",
        "gpus": [
            {"name": "NVIDIA A100", "vram_mb": 81920, "index": 0},
        ],
        "brev_env": "w4bk0yrmp",
        "brev_org": "org-37L5GKY1mkuxGDVvutsugq3Kix1",
        "brev_url": "https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/w4bk0yrmp",
        "captured": "2026-04-07T08:45:00Z",
        "ip": "204.52.24.184",
        "zone": "us-east1-a",
        "provider": "Crusoe Energy",
        "cpu_cores": 12,
        "ram_gb": 120,
        "disk_gb": 384,
        "capabilities": ["agent_training", "agent_inference", "fine_tuning", "swarm_orchestration"],
    },
    "brev-7km48ok7h": {
        "host": "7km48ok7h",
        "role": "machine_awareness",
        "gpus": [
            {"name": "NVIDIA T4", "vram_mb": 16384, "index": 0},
        ],
        "brev_env": "7km48ok7h",
        "brev_org": "org-37L5GKY1mkuxGDVvutsugq3Kix1",
        "brev_url": "https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/7km48ok7h",
        "captured": "2026-04-07T09:00:00Z",
        "capabilities": ["customer_service_ai", "machine_awareness", "recursive_self_evolution", "heavy_execution"],
    },
    "pyra_isosceles-hermes-yt1an7ov9": {
        "host": "hermes-dashboard-yt1an7ov9.brevlab.com",
        "role": "pyra_isosceles_new_boss_flagship",
        "sandbox": "pyra_sandbox",
        "vault": "swiss_vault",
        "absorbed": "hermes fully absorbed and rebranded to PyraIsosceles / PyraPower",
        "note": "The place we need to use: https://hermes-dashboard-yt1an7ov9.brevlab.com/sessions for New Boss runs (16min quick + 5min break + 60min full), all sessions, evidence, attested judgments with confidence and charisma",
    },
}

BRIDGE_URL = os.getenv(
    "PYRACLAW_BRIDGE_URL",
    "https://pyraclaw-agent.dd7agents.workers.dev",
)
H100_RAG_URL = os.getenv("H100_RAG_URL", "http://brev-h8f02ie72:8889")

# ── Pradepth Components (mirrored from notebook) ────────────────────────
PRADEPTH_STATUS = {
    "hope_kernel": "running",
    "love_os": "hardened",
    "jellyfish_cns": {"nodes": 77, "max_hops": 8},
    "compliance": {"passed": 24, "total": 24, "status": "COMPLIANT"},
    "hal_seal": HAL_SEAL,
    "doi": "10.5281/zenodo.pyraclaw-d4ab3ede",
}


@dataclass
class FabricDevice:
    name: str
    device_type: str  # GPU, CPU, NPU
    vram_mb: int = 0
    instance: str = ""
    status: str = "ONLINE"


@dataclass
class FabricNode:
    instance_id: str
    host: str
    role: str
    devices: List[FabricDevice] = field(default_factory=list)
    reachable: bool = False
    last_probe: float = 0.0


class PyraHALClient:
    """Client for the PyraHAL compute fabric. Routes work to the right GPU."""

    def __init__(self):
        self.nodes: Dict[str, FabricNode] = {}
        self._load_topology()

    def _load_topology(self):
        """Load known fabric topology from captured notebook data."""
        for instance_id, info in FABRIC_TOPOLOGY.items():
            devices = []
            for gpu in info.get("gpus", []):
                devices.append(FabricDevice(
                    name=gpu["name"],
                    device_type="GPU",
                    vram_mb=gpu["vram_mb"],
                    instance=instance_id,
                ))
            self.nodes[instance_id] = FabricNode(
                instance_id=instance_id,
                host=info["host"],
                role=info["role"],
                devices=devices,
            )

    def total_vram_gb(self) -> float:
        """Total GPU VRAM across the entire fabric."""
        total_mb = sum(
            d.vram_mb
            for node in self.nodes.values()
            for d in node.devices
            if d.device_type == "GPU"
        )
        return round(total_mb / 1024, 1)

    def best_gpu_node(self, min_vram_gb: float = 0) -> Optional[FabricNode]:
        """Find the node with the most available GPU VRAM."""
        gpu_nodes = []
        for node in self.nodes.values():
            node_vram = sum(d.vram_mb for d in node.devices if d.device_type == "GPU")
            if node_vram / 1024 >= min_vram_gb:
                gpu_nodes.append((node, node_vram))
        if not gpu_nodes:
            return None
        gpu_nodes.sort(key=lambda x: x[1], reverse=True)
        return gpu_nodes[0][0]

    def route_rag_query(self, query: str, model_vram_gb: float = 40) -> Dict:
        """Route a RAG query to the best available GPU node."""
        target = self.best_gpu_node(min_vram_gb=model_vram_gb)
        if not target:
            return {
                "status": "no_gpu_available",
                "required_vram_gb": model_vram_gb,
                "fabric_total_vram_gb": self.total_vram_gb(),
            }

        return {
            "status": "routed",
            "target_node": target.instance_id,
            "target_host": target.host,
            "target_role": target.role,
            "target_vram_mb": sum(d.vram_mb for d in target.devices if d.device_type == "GPU"),
            "query_preview": query[:200],
            "model_vram_gb": model_vram_gb,
            "bridge": BRIDGE_URL,
        }

    async def probe_bridge(self) -> Dict:
        """Probe the NemoClaw bridge for live fabric status."""
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(f"{BRIDGE_URL}/health")
                if resp.status_code == 200:
                    return {"bridge": "online", "data": resp.json()}
        except Exception as e:
            return {"bridge": "unreachable", "error": str(e)}
        return {"bridge": "error"}

    async def probe_h100(self) -> Dict:
        """Probe the H100 RAG worker for live GPU status."""
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(f"{H100_RAG_URL}/api/status")
                if resp.status_code == 200:
                    data = resp.json()
                    # Update live topology
                    if "h100-rag" in self.nodes:
                        self.nodes["h100-rag"].reachable = True
                        self.nodes["h100-rag"].last_probe = time.time()
                    return {"h100": "online", "data": data}
        except Exception as e:
            return {"h100": "unreachable", "error": str(e)}
        return {"h100": "error"}

    def fabric_status(self) -> Dict:
        """Full fabric status report."""
        all_gpus = [
            {"name": d.name, "vram_mb": d.vram_mb, "instance": d.instance}
            for node in self.nodes.values()
            for d in node.devices
            if d.device_type == "GPU"
        ]
        return {
            "pyrahal": "v1.1.0",
            "total_nodes": len(self.nodes),
            "total_gpus": len(all_gpus),
            "total_vram_gb": self.total_vram_gb(),
            "gpu_inventory": all_gpus,
            "nodes": {
                nid: {
                    "host": n.host,
                    "role": n.role,
                    "devices": len(n.devices),
                    "reachable": n.reachable,
                }
                for nid, n in self.nodes.items()
            },
            "pradepth": PRADEPTH_STATUS,
            "bridge": BRIDGE_URL,
            "phi": PHI,
            "doi": DOI,
            "hal_seal": HAL_SEAL,
        }


def qdp_seal_fabric(fabric_status: Dict) -> Dict:
    """QDP 4-layer seal on fabric status snapshot."""
    raw = json.dumps(fabric_status, sort_keys=True).encode("utf-8")
    return {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sha512": hashlib.sha512(raw).hexdigest()[:32],
        "sha3_256": hashlib.sha3_256(raw).hexdigest(),
        "sha3_512": hashlib.sha3_512(raw).hexdigest()[:32],
        "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sealed_by": "iaia-cyber/pyrahal",
    }
