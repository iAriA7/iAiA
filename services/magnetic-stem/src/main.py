"""
PyraClaw Magnetic Stem — MagneticStemRuntime
=============================================
The central orchestrator for the Magnetic RAG super system.
Handles the full arrival lifecycle:

  Arrival → Schema Gate → Guardian Bridge → Wash Runtime →
  Registry → RAG Index → Vault Attestation → Task Router

Sub-modules are imported at module level so ``unittest.mock.patch``
can intercept them by name (e.g. ``@patch("main.WashRuntime")``).

DD7 International GmbH | Patent: PCT/EP2025/080977
DOI: 10.5281/zenodo.18910246
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# ── Sub-module imports (patchable by tests) ──────────────────────────────────
from audit_logger import AuditLogger
from dead_letter_handler import DeadLetterHandler
from guardian_bridge import GuardianBridge
from metrics_server import RuntimeMetrics
from task_router import TaskRouter
from vault_client import VaultClient
from wash_runtime import WashRuntime


# ── Constants ────────────────────────────────────────────────────────────────
REQUIRED_FIELDS = {"raw_name", "brev_env_id", "provider", "wash_status", "assigned_id"}
VALID_PROVIDERS = {"brev", "lightning", "azure", "gcp", "aws", "unknown"}


# ── RAG Indexer ──────────────────────────────────────────────────────────────

class RAGIndexer:
    """
    Lightweight RAG indexer stub.

    In production this connects to the H100 RAG pipeline; here it
    provides the ``index_agent`` / ``from_env`` interface the runtime
    expects.
    """

    def __init__(self, index_dir: Optional[Path] = None) -> None:
        self._index_dir = index_dir or Path(
            os.environ.get("RAG_INDEX_PATH", "/tmp/rag_index")
        )
        self._index_dir.mkdir(parents=True, exist_ok=True)
        self._docs: List[Dict[str, Any]] = []

    @classmethod
    def from_env(cls) -> "RAGIndexer":
        return cls()

    def index_agent(self, agent_record: Dict[str, Any]) -> None:
        """Add an agent record to the RAG corpus."""
        self._docs.append(agent_record)

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Trivial keyword search (production uses vector similarity)."""
        results = []
        q_lower = query.lower()
        for doc in self._docs:
            text = json.dumps(doc).lower()
            if q_lower in text:
                results.append(doc)
            if len(results) >= top_k:
                break
        return results


# ── Magnetic Stem Runtime ────────────────────────────────────────────────────

class MagneticStemRuntime:
    """
    Central orchestrator for the Magnetic RAG super system.

    Lifecycle::

        runtime = MagneticStemRuntime()
        runtime.boot()
        runtime.handle_arrival(path_to_arrival_json)
    """

    def __init__(self) -> None:
        # Paths from env
        self._registry_dir = Path(os.environ.get("AGENT_REGISTRY_PATH", "/tmp/registry"))
        self._arrivals_dir = Path(os.environ.get("ARRIVALS_PATH", "/tmp/incoming"))
        self._washed_dir = Path(os.environ.get("WASHED_PATH", "/tmp/washed"))
        self._quarantine_dir = Path(os.environ.get("QUARANTINE_PATH", "/tmp/quarantine"))
        self._dead_letter_dir = Path(os.environ.get("DEAD_LETTER_PATH", "/tmp/dead_letter"))
        self._task_queue_dir = Path(os.environ.get("TASK_QUEUE_PATH", "/tmp/tasks"))
        self._audit_log_path = Path(os.environ.get("AUDIT_LOG_PATH", "/tmp/audit/audit.jsonl"))

        # Sub-systems (initialised in boot)
        self._metrics: Optional[RuntimeMetrics] = None
        self._audit: Optional[AuditLogger] = None
        self._dead_letter: Optional[DeadLetterHandler] = None
        self._wash: Optional[WashRuntime] = None
        self._rag: Optional[RAGIndexer] = None
        self._vault: Optional[VaultClient] = None
        self._router: Optional[TaskRouter] = None

        # In-memory registry mirror
        self._registry_path = self._registry_dir / "agents_live.json"
        self._agents: List[Dict[str, Any]] = []

    # ── Boot ─────────────────────────────────────────────────────────────
    def boot(self) -> None:
        """Initialise all sub-systems and ensure directories exist."""
        for d in (
            self._registry_dir,
            self._arrivals_dir,
            self._washed_dir,
            self._quarantine_dir,
            self._dead_letter_dir,
            self._task_queue_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)
        self._audit_log_path.parent.mkdir(parents=True, exist_ok=True)

        self._metrics = RuntimeMetrics()
        self._audit = AuditLogger(log_path=self._audit_log_path)
        self._dead_letter = DeadLetterHandler(dead_letter_dir=self._dead_letter_dir)
        self._wash = WashRuntime.from_env()
        self._rag = RAGIndexer.from_env()
        self._vault = VaultClient.from_env()
        self._router = TaskRouter(queue_dir=self._task_queue_dir, metrics=self._metrics)

        # Load existing registry
        if self._registry_path.exists():
            data = json.loads(self._registry_path.read_text(encoding="utf-8"))
            self._agents = data.get("agents", [])
        else:
            self._agents = []
            self._persist_registry()

        self._audit.log("boot", stage="startup", result="booting")
        self._metrics.set("runtime_status", "running")

    # ── Schema Gate ──────────────────────────────────────────────────────
    def _validate_schema(self, arrival: Dict[str, Any]) -> Optional[str]:
        """
        Validate required fields and enum constraints.

        Returns an error string on failure, or ``None`` on success.
        """
        missing = REQUIRED_FIELDS - set(arrival.keys())
        if missing:
            return f"schema_validation: missing fields {sorted(missing)}"

        provider = arrival.get("provider", "")
        if provider not in VALID_PROVIDERS:
            return f"schema_validation: invalid provider '{provider}', must be one of {sorted(VALID_PROVIDERS)}"

        return None

    # ── Handle Arrival ───────────────────────────────────────────────────
    def handle_arrival(self, arrival_path: Path) -> None:
        """
        Process a single arrival JSON file through the full pipeline.

        Steps:
          1. Parse JSON
          2. Schema gate
          3. Guardian bridge
          4. Wash runtime
          5. Registry insertion
          6. RAG indexing
          7. Vault attestation
          8. Task routing
        """
        self._metrics.inc("arrivals_seen")

        # ── 1. Parse ─────────────────────────────────────────────────────
        try:
            raw = arrival_path.read_text(encoding="utf-8")
            arrival = json.loads(raw)
        except (json.JSONDecodeError, OSError) as exc:
            self._dead_letter.record_failure(
                source_path=str(arrival_path),
                payload={},
                error=f"parse_error: {exc}",
                stage="parse",
            )
            self._metrics.inc("arrivals_dead_lettered")
            return

        # ── 2. Schema gate ───────────────────────────────────────────────
        schema_err = self._validate_schema(arrival)
        if schema_err:
            self._dead_letter.record_failure(
                source_path=str(arrival_path),
                payload=arrival,
                error=schema_err,
                stage="schema_gate",
            )
            self._audit.log(
                "schema_rejected",
                stage="schema_gate",
                result="dead_lettered",
                agent_id=arrival.get("assigned_id"),
            )
            self._metrics.inc("arrivals_dead_lettered")
            return

        self._audit.log(
            "arrival_validated",
            stage="schema_gate",
            result="OK",
            agent_id=arrival.get("assigned_id"),
        )

        # ── 3. Guardian bridge ───────────────────────────────────────────
        verdict = GuardianBridge.evaluate_arrival(arrival)
        if verdict is not None and not verdict.get("allowed", True):
            # Quarantine
            self._wash.quarantine(arrival, reason=verdict.get("reason", "guardian_block"))
            self._audit.log(
                "quarantined",
                stage="guardian",
                result="QUARANTINE",
                agent_id=arrival.get("assigned_id"),
                risk_score=verdict.get("risk_score"),
            )
            self._metrics.inc("arrivals_quarantined")
            return

        # ── 4. Wash runtime ──────────────────────────────────────────────
        washed = self._wash.process_arrival(arrival)
        self._audit.log_transition(
            agent_id=washed["assigned_id"],
            from_state="ARRIVAL",
            to_state="DORMANT",
            reason="wash_complete",
            seal=washed.get("capsule_seal", ""),
        )

        # ── 5. Registry insertion ────────────────────────────────────────
        agent_record = {
            "name": washed["sovereign_name"],
            "assigned_id": washed["assigned_id"],
            "tier": washed["tier"],
            "role": washed["role"],
            "style_code": washed["style_code"],
            "brev_env_id": washed["brev_env_id"],
            "provider": washed["provider"],
            "region": washed["region"],
            "hardening_score": washed["hardening_score"],
            "capsule_seal": washed["capsule_seal"],
            "capsule_doi": washed.get("capsule_doi", ""),
            "registered_at": time.time(),
        }
        self._agents.append(agent_record)
        self._persist_registry()
        self._metrics.inc("agents_registered")

        self._audit.log(
            "agent_registered",
            stage="registry",
            result="OK",
            agent_id=washed["assigned_id"],
        )

        # ── 6. RAG indexing ──────────────────────────────────────────────
        self._rag.index_agent(agent_record)

        # ── 7. Vault attestation ─────────────────────────────────────────
        self._vault.write_attestation(
            agent_id=washed["assigned_id"],
            sovereign_name=washed["sovereign_name"],
            capsule_seal=washed["capsule_seal"],
            capsule_doi=washed.get("capsule_doi", ""),
        )

        # ── 8. Task routing ──────────────────────────────────────────────
        self._router.submit_from_event("agent_registered", {
            "agent_id": washed["assigned_id"],
            "priority": washed.get("priority", "normal"),
            "name": washed["sovereign_name"],
        })

        self._audit.log(
            "task_routed",
            stage="routing",
            result="running",
            agent_id=washed["assigned_id"],
        )

    # ── Registry Persistence ─────────────────────────────────────────────
    def _persist_registry(self) -> None:
        """Atomically write the agents list to disk."""
        data = {"agents": self._agents, "updated_at": time.time()}
        tmp = self._registry_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.rename(self._registry_path)
