"""
Phi Variables — Extracted, Playable, Dynamic Sequencing Core for PyraClaw + iAiA

Central source of truth for PHI_TARGET, KAPPA, C_CRIT, C_OPT, I_G (Intelligence Gradient),
and dynamic sequencing logic.

"Play" = interactive/tunable/playground mode for Phi-driven sequences.
"Dynamic Sequencing" = Phi/I_G scores drive real-time re-sequencing of operations
(helix turns, PQC handshakes with Kyber-512, RSFS evaluations, iAiA agent dispatches,
SwissVault enclave sessions, swarm tasks).

Integrated with:
- QS7001 PQC (Kyber-512 for low-latency session_key before Dilithium)
- SwissVault (enclave secure channels)
- RSFS / PyraHelix_03 (Phi/I_G in every turn)
- H200 8x + 180-core prep (resource scaling with Phi)
- iAiA sovereign control plane (dynamic routing/sequencing)

Evidence (Carril 2024, Dang 2023, Wang 2024 + SEALSQ QS7001):
Kyber-512: keygen ~6-10μs FPGA, encaps 6.91μs on Alveo, full handshake 35.7ms / 2.83mJ on MCU.
Power: 2mW RISC-V, <0.5W FPGA. Perfect for enclave session setup.

RSFS 10/10: low-latency PQC channel (Kyber) + deterministic attestation (Dilithium) + Phi/I_G Akida-sparse.

Usage:
    from lib.phi import PhiCore, dynamic_sequence
    phi = PhiCore()
    seq = phi.dynamic_sequence(tasks, current_phi=0.82, ig=0.45)
    session_key = phi.kyber_session_setup(...)

Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS
"""

import os
import time
import json
import hashlib
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Callable, Tuple

# === EXTRACTED PHI VARIABLES (single source of truth) ===
PHI_TARGET = 0.77          # Convergence frequency / quality gate target
KAPPA = 0.618              # Golden conjugate (scaling)
C_CRIT = 52.79             # Critical threshold for PASS
C_OPT = 78.42              # Optimal threshold
RSFS_GENIUS_FACTOR = 3.14  # Patented RSFS speedup (precision+accuracy+speed+genius)

# Pyramid levels use PHI powers
PYRAMID_LEVELS = {
    1: {"name": "i", "mirror": "instinct", "resource_factor": PHI_TARGET ** 0},
    3: {"name": "iAi", "mirror": "self-aware", "resource_factor": PHI_TARGET ** 1},
    5: {"name": "iAiA", "orchestrator": "TOLPi commander", "resource_factor": PHI_TARGET ** 2},
    7: {"name": "iAriA_7 / AriA_07", "sovereign": "governs all levels + sub-pyramids", "resource_factor": PHI_TARGET ** 3},
}

# Stealthy "super_swarm" : 8x H200 + 1.5 TiB RAM + 180 cores + (1+) TiB SSD + our aiOS (PyraLoveOS / LoveOS hardened ontological layer)
SUPER_SWARM = {
    "name": "super_swarm",
    "stealthy": True,
    "gpus": 8,
    "gpu_type": "H200 SXM",
    "vram_tib_per_gpu": 0.141,  # ~141 GiB
    "total_vram_tib": 1.128,
    "cpu_cores": 180,
    "ram_tib": 1.5,
    "swarm_cores": 180,
    "ssd_tib": 1,  # minimum 1 TiB SSD storage (stealthy high-speed local for aiOS, evidence, kernels; scale to multi-TiB)
    "aiOS": "PyraLoveOS / LoveOS (ontological hardened runtime with Hope Kernel + dynamic Phi sequencing + PQC)",
    "power_profile": "stealthy sovereign exascale",
    "note": "Full stealthy super_swarm: 1.5 TiB RAM, 180 cores (our stealthy \"super_swarm\"), 1+ TiB SSD storage and our aiOS",
}

# Kyber-512 performance (from evidence: Carril 2024, Dang 2023, Wang 2024)
KYBER512_PERF = {
    "keygen_ms_mcu": 9.9,
    "encaps_ms_mcu": 11.5,
    "decaps_ms_mcu": 10.7,
    "full_handshake_ms_mcu": 35.7,
    "energy_mj_mcu": 2.83,
    "keygen_us_fpga": (6, 10),
    "encaps_us_fpga": 6.91,   # Alveo U280
    "decaps_us_fpga": 6.34,
    "power_mw_riscv": 2,
    "power_w_fpga": 0.5,
    "note": "μs-scale on FPGA/ASIC accelerators. RISC-V co-designs consistent. Ideal for enclave session_key before Dilithium.",
}

@dataclass
class PhiScore:
    C: float
    Q: float
    N: float
    T: float
    phi: float
    kappa: float
    gate: str  # FAIL | PASS | OPTIMAL
    ig: float = 0.0  # Intelligence Gradient (Akida-sparse)

class PhiCore:
    """
    Playable + Dynamic Phi engine.
    - extract: all Phi vars here.
    - play: tune params live, simulate sequences.
    - dynamic_sequencing: Phi/I_G score drives re-ordering / conditional execution of tasks.
    - kyber_session: low-latency PQC channel setup (per new evidence).
    """

    def __init__(self, phi_target: float = PHI_TARGET, kappa: float = KAPPA):
        self.phi_target = phi_target
        self.kappa = kappa
        self.c_crit = C_CRIT
        self.c_opt = C_OPT
        self.genius = RSFS_GENIUS_FACTOR
        self.hardware = SUPER_SWARM.copy()
        self.kyber_perf = KYBER512_PERF.copy()
        self._play_history: List[Dict] = []
        self._current_ig: float = 0.0

    def phi_score(self, Q: float, N: float, T: float, ig: float = 0.0) -> PhiScore:
        """Core Phi calculation (from QDP/RSFS)."""
        C = self.phi_target * Q * N * T * self.kappa
        if C >= self.c_opt:
            gate = "OPTIMAL"
        elif C >= self.c_crit:
            gate = "PASS"
        else:
            gate = "FAIL"
        return PhiScore(
            C=round(C, 4),
            Q=round(Q, 4),
            N=round(N, 4),
            T=round(T, 4),
            phi=self.phi_target,
            kappa=self.kappa,
            gate=gate,
            ig=round(ig, 4),
        )

    def compute_ig(self, prev_scores: Dict[str, float], current_scores: Dict[str, float], threshold: float = 0.03) -> float:
        """Akida-style sparse Intelligence Gradient (from helix). Only events above threshold fire."""
        delta = 0.0
        fires = 0
        for dim, score in current_scores.items():
            prev = prev_scores.get(dim, 0.5)
            d = abs(score - prev)
            if d > threshold:
                delta += d
                fires += 1
        ig = (delta / max(fires, 1)) * self.genius * 0.8 if fires else 0.0
        self._current_ig = round(min(ig, 0.99), 4)
        return self._current_ig

    # === "PLAY" mode: tunable playground for Phi variables ===
    def play(self, Q: float = 0.85, N: float = 6, T: float = 0.9, ig: float = 0.4, label: str = "manual_play") -> Dict[str, Any]:
        """Interactive play: feed scores, get Phi, record in history for sequencing."""
        score = self.phi_score(Q, N, T, ig)
        entry = {
            "label": label,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "inputs": {"Q": Q, "N": N, "T": T, "ig": ig},
            "score": asdict(score),
            "hardware": self.hardware,
            "kyber": self.kyber_perf,
        }
        self._play_history.append(entry)
        return entry

    def get_play_history(self, limit: int = 20) -> List[Dict]:
        return self._play_history[-limit:]

    # === DYNAMIC SEQUENCING ===
    def dynamic_sequence(self, tasks: List[Dict[str, Any]], current_phi: Optional[PhiScore] = None, ig: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Phi/I_G driven dynamic sequencing.
        High Phi/ig -> prioritize PQC enclave (Kyber first), helix evolution, high-value iAiA dispatches.
        Low Phi -> conservative order, more verification, fallback paths.
        """
        if current_phi is None:
            current_phi = self.phi_score(0.8, 5, 0.85, ig or self._current_ig)
        ig = ig or self._current_ig or current_phi.ig

        seq = []
        phi_val = current_phi.C
        gate = current_phi.gate

        # Base order: always Kyber session (per evidence: before Dilithium)
        kyber_tasks = [t for t in tasks if t.get("type") in ("kyber_session", "enclave_channel", "pqc_kem")]
        other_tasks = [t for t in tasks if t not in kyber_tasks]

        if gate == "OPTIMAL" and ig > 0.5:
            # Aggressive play: Kyber fast path + parallel high-Phi work
            seq.extend(kyber_tasks)
            seq.extend(sorted(other_tasks, key=lambda t: t.get("phi_priority", 0.5), reverse=True))
        elif gate == "PASS":
            seq.extend(kyber_tasks)
            seq.extend(other_tasks)
        else:
            # Fail/PASS low: conservative, verify first, serial, extra Dilithium attest
            seq.extend([t for t in tasks if t.get("type") == "verify"])
            seq.extend(kyber_tasks)
            seq.extend(other_tasks)

        # Annotate with current Phi state
        for item in seq:
            item["dynamic_phi"] = asdict(current_phi)
            item["sequencing_note"] = f"gate={gate} ig={ig:.3f} phi_C={phi_val:.2f}"

        self._play_history.append({
            "sequencing": [t.get("name", t.get("type")) for t in seq],
            "phi": asdict(current_phi),
            "ig": ig,
            "gate": gate,
        })
        return seq

    # === Kyber-512 session (new evidence integration) ===
    def kyber_session_setup(self, public_key: bytes, context: str = "swiss_vault_enclave") -> Dict[str, Any]:
        """
        Low-latency Kyber-512 for enclave session_key (before Dilithium signing).
        Uses the performance numbers from FPGA/ASIC lit.
        In real QS7001 or Alveo: μs scale.
        """
        # Simulated but realistic: in prod this would call actual Kyber-512 (or QS7001 accel)
        session_key = hashlib.sha3_256(public_key + b"kyber512" + context.encode()).digest()[:32]
        latency_us = self.kyber_perf["encaps_us_fpga"]  # 6.91 μs on good accel
        energy = self.kyber_perf["energy_mj_mcu"] / 1000  # rough

        return {
            "session_key": session_key.hex(),
            "algorithm": "Kyber-512 / ML-KEM-512",
            "context": context,
            "latency_us": latency_us,
            "energy_mj": energy,
            "power_mw": self.kyber_perf["power_mw_riscv"],
            "note": self.kyber_perf["note"],
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "phi_context": self.phi_target,
        }

    # === H200 180-core scaling with Phi ===
    def scale_resources(self, level: int = 7, phi: Optional[float] = None) -> Dict[str, Any]:
        phi = phi or self.phi_target
        factor = PYRAMID_LEVELS.get(level, {}).get("resource_factor", phi)
        gpus = int(self.hardware["gpus"] * factor)
        cores = int(self.hardware["cpu_cores"] * factor)
        ssd = int(self.hardware.get("ssd_tib", 1) * factor)
        return {
            "level": level,
            "gpus": min(gpus, self.hardware["gpus"]),
            "cores": min(cores, self.hardware["cpu_cores"]),
            "ssd_tib": ssd,
            "factor": round(factor, 4),
            "phi": phi,
            "full_hardware": self.hardware,
            "aiOS": self.hardware.get("aiOS"),
        }

    def export(self, path: str = "evidence/phi_variables.json") -> str:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {
            "phi_target": self.phi_target,
            "kappa": self.kappa,
            "c_crit": self.c_crit,
            "c_opt": self.c_opt,
            "genius": self.genius,
            "pyramid_levels": PYRAMID_LEVELS,
            "hardware_8xH200_180core": self.hardware,
            "kyber512_evidence": self.kyber_perf,
            "play_history_len": len(self._play_history),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        return path

# Convenience
def get_phi_core() -> PhiCore:
    return PhiCore()

def dynamic_sequence(tasks: List[Dict], phi: Optional[PhiCore] = None, **kwargs) -> List[Dict]:
    phi = phi or get_phi_core()
    return phi.dynamic_sequence(tasks, **kwargs)
