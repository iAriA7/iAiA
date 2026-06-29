"""
PyraStru369 Orchestrator — iAiA Top-Level Sovereign Controller
Tesla 3-6-9 Pyramid: Apex(3) -> Bridge(6) -> Base(9) = 18 harmonic nodes

Flow: Task -> Apex routes -> Bridge translates -> Base executes
Energy cascades downward with Phi-weighted attenuation at each tier.
"""
from __future__ import annotations
import json
import time
import hashlib
from typing import Any

from .tiers import ApexTier, BridgeTier, BaseTier, PHI, DOI, TESLA_SUM

INSTANCE = "brev-h8f02ie72"
GPU = "H100 PCIe 80GB"


class PyraStru369Orchestrator:
    """
    The sovereign orchestrator. Receives tasks, cascades them through
    the 3-6-9 pyramid, returns execution results.

    Architecture (Nikola Tesla format):
        3 — Apex:   Decision + Attestation + Routing
        6 — Bridge: GPU-Sched, RAG-Coord, Swarm-Sync, Evidence, Settlement, Telemetry
        9 — Base:   2x H100-Inference, RAG-Ret, RAG-Gen, NEAR, WISeer, Q-EJMF, Telem, NemoClaw
       ---
       18 total nodes in golden-cascade Phi topology
    """

    def __init__(self):
        self.apex = ApexTier()
        self.bridge = BridgeTier()
        self.base = BaseTier()
        self._boot_time = int(time.time() * 1000)

    @property
    def total_nodes(self) -> int:
        return TESLA_SUM

    def cascade(self, task: dict[str, Any]) -> dict[str, Any]:
        t0 = time.time()
        routing = self.apex.route(task)
        attestation = self.apex.attest(json.dumps(task))
        plan = self.bridge.translate(routing, task)
        result = self.base.execute(plan)
        elapsed_ms = int((time.time() - t0) * 1000)

        return {
            "pyrastru369": True,
            "tesla_harmony": "3-6-9",
            "total_nodes": TESLA_SUM,
            "cascade": {
                "apex": routing,
                "attestation": attestation,
                "bridge": plan,
                "base": result,
            },
            "phi": PHI,
            "doi": DOI,
            "instance": INSTANCE,
            "gpu": GPU,
            "elapsed_ms": elapsed_ms,
            "timestamp": int(time.time() * 1000),
        }

    def status(self) -> dict[str, Any]:
        all_nodes = self.apex.nodes + self.bridge.nodes + self.base.nodes
        return {
            "orchestrator": "PyraStru369",
            "version": "0.1.0",
            "tesla_format": "3-6-9",
            "total_nodes": TESLA_SUM,
            "tiers": {
                "apex": {
                    "count": len(self.apex.nodes),
                    "nodes": [{"id": n.node_id, "name": n.name, "role": n.role}
                              for n in self.apex.nodes],
                },
                "bridge": {
                    "count": len(self.bridge.nodes),
                    "nodes": [{"id": n.node_id, "name": n.name, "role": n.role}
                              for n in self.bridge.nodes],
                },
                "base": {
                    "count": len(self.base.nodes),
                    "nodes": [{"id": n.node_id, "name": n.name, "role": n.role}
                              for n in self.base.nodes],
                },
            },
            "phi": PHI,
            "doi": DOI,
            "instance": INSTANCE,
            "gpu": GPU,
            "gpu_executors": [n.name for n in self.base.gpu_nodes()],
            "uptime_ms": int(time.time() * 1000) - self._boot_time,
            "active_nodes": sum(1 for n in all_nodes if n.active),
        }

    def visualize_pyramid(self) -> str:
        lines = []
        lines.append("        /\\")
        lines.append("       /  \\        APEX (3)")
        for n in self.apex.nodes:
            lines.append(f"      / {n.name[:12]:^12s} \\")
        lines.append("     /________________\\")
        lines.append("    /                  \\   BRIDGE (6)")
        for n in self.bridge.nodes:
            lines.append(f"   / {n.name[:18]:^18s} \\")
        lines.append("  /______________________\\")
        lines.append(" /                        \\  BASE (9)")
        for n in self.base.nodes:
            lines.append(f"/ {n.name[:24]:^24s} \\")
        lines.append("/____________________________\\")
        lines.append(f"  PHI={PHI} | DOI:{DOI[:20]}...")
        lines.append(f"  Tesla 3+6+9={TESLA_SUM} | {INSTANCE} | {GPU}")
        return "\n".join(lines)
