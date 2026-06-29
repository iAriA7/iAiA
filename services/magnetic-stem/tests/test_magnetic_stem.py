"""
PyraClaw Magnetic Stem — Extended Integration Tests
=====================================================
Covers:
  1. Original: arrival → wash → registry flow
  2. Schema validation gate (bad arrival → dead-letter)
  3. Quarantine flow (high-threat arrival → quarantine)
  4. Dead-letter handler: record + move
  5. Audit logger: chain digest integrity
  6. Vault client: HMAC signing + nonce replay rejection
  7. Wash runtime: HMAC capsule seal + hardening score
  8. Task router: priority ordering + retry on failure
  9. Guardian bridge: passthrough mode (no guardian installed)
 10. Metrics: increments on every significant event
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import queue
import tempfile
import threading
import time
from pathlib import Path
from unittest import TestCase
from unittest.mock import MagicMock, patch


# ─────────────────────────────────────────────
# Helper: build a valid arrival dict
# ─────────────────────────────────────────────

def _valid_arrival(overrides: dict | None = None) -> dict:
    base = {
        "raw_name":    "openclaw-test",
        "brev_env_id": "abcd1234",
        "provider":    "brev",
        "wash_status": "ARRIVAL_QUEUED",
        "assigned_id": 100,
        "region":      "oregon",
        "priority":    "normal",
    }
    if overrides:
        base.update(overrides)
    return base


# ─────────────────────────────────────────────
# 1. Original arrival → registry flow
# ─────────────────────────────────────────────

class TestOriginalArrivalFlow(TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        for d in ("registry", "incoming", "washed", "quarantine", "dead_letter", "tasks", "audit"):
            (self.base / d).mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.temp.cleanup()

    @patch("main.RAGIndexer")
    @patch("main.VaultClient")
    @patch("main.WashRuntime")
    @patch("main.GuardianBridge")
    def test_arrival_to_registry(self, guardian_cls, wash_cls, vault_cls, rag_cls) -> None:
        guardian_cls.evaluate_arrival.return_value = None  # passthrough
        wash   = wash_cls.from_env.return_value
        rag    = rag_cls.from_env.return_value
        vault  = vault_cls.from_env.return_value

        wash.process_arrival.return_value = {
            "assigned_id":     100,
            "sovereign_name":  "Cleo_3",
            "tier":            "EXTERNAL",
            "role":            "washed_sovereign",
            "style_code":      "GHOST",
            "brev_env_id":     "abcd1234",
            "provider":        "brev",
            "region":          "oregon",
            "hardening_score": 0.75,
            "capsule_seal":    "abc123",
            "capsule_doi":     "10.5281/zenodo.18910246",
            "washed":          True,
            "priority":        "normal",
        }

        env = {
            "AGENT_REGISTRY_PATH": str(self.base / "registry"),
            "ARRIVALS_PATH":       str(self.base / "incoming"),
            "WASHED_PATH":         str(self.base / "washed"),
            "QUARANTINE_PATH":     str(self.base / "quarantine"),
            "DEAD_LETTER_PATH":    str(self.base / "dead_letter"),
            "TASK_QUEUE_PATH":     str(self.base / "tasks"),
            "AUDIT_LOG_PATH":      str(self.base / "audit" / "audit.jsonl"),
        }
        with patch.dict("os.environ", env, clear=False):
            from main import MagneticStemRuntime
            runtime = MagneticStemRuntime()
            runtime.boot()

            path = self.base / "incoming" / "arrival.json"
            path.write_text(json.dumps(_valid_arrival()), encoding="utf-8")
            runtime.handle_arrival(path)

        reg_file = self.base / "registry" / "agents_live.json"
        self.assertTrue(reg_file.exists())
        data = json.loads(reg_file.read_text(encoding="utf-8"))
        self.assertEqual(len(data["agents"]), 1)
        self.assertEqual(data["agents"][0]["name"], "Cleo_3")
        rag.index_agent.assert_called()
        vault.write_attestation.assert_called()


# ─────────────────────────────────────────────
# 2. Schema validation gate
# ─────────────────────────────────────────────

class TestSchemaValidationGate(TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        for d in ("registry", "incoming", "washed", "quarantine", "dead_letter", "tasks", "audit"):
            (self.base / d).mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.temp.cleanup()

    @patch("main.RAGIndexer")
    @patch("main.VaultClient")
    @patch("main.WashRuntime")
    @patch("main.GuardianBridge")
    def test_missing_required_field_dead_lettered(self, guardian_cls, wash_cls, vault_cls, rag_cls) -> None:
        """Arrival missing 'provider' → schema gate rejects → dead-letter."""
        guardian_cls.evaluate_arrival.return_value = None

        bad_arrival = {
            "raw_name":    "bad-arrival",
            "brev_env_id": "zzzz9999",
            # "provider" intentionally missing
            "wash_status": "ARRIVAL_QUEUED",
            "assigned_id": 200,
        }

        env = {
            "AGENT_REGISTRY_PATH": str(self.base / "registry"),
            "ARRIVALS_PATH":       str(self.base / "incoming"),
            "DEAD_LETTER_PATH":    str(self.base / "dead_letter"),
            "TASK_QUEUE_PATH":     str(self.base / "tasks"),
            "AUDIT_LOG_PATH":      str(self.base / "audit" / "audit.jsonl"),
        }
        with patch.dict("os.environ", env, clear=False):
            from main import MagneticStemRuntime
            runtime = MagneticStemRuntime()
            runtime.boot()

            path = self.base / "incoming" / "bad.json"
            path.write_text(json.dumps(bad_arrival), encoding="utf-8")
            runtime.handle_arrival(path)

        # Should NOT appear in registry
        reg_file = self.base / "registry" / "agents_live.json"
        data = json.loads(reg_file.read_text(encoding="utf-8"))
        self.assertEqual(len(data["agents"]), 0)

        # Should appear in dead_letter
        dead_files = list((self.base / "dead_letter").glob("dead-schema_gate-*.json"))
        self.assertGreater(len(dead_files), 0)
        dead = json.loads(dead_files[0].read_text(encoding="utf-8"))
        self.assertEqual(dead["stage"], "schema_gate")
        self.assertIn("schema_validation", dead["error"])

    @patch("main.RAGIndexer")
    @patch("main.VaultClient")
    @patch("main.WashRuntime")
    @patch("main.GuardianBridge")
    def test_invalid_provider_enum_dead_lettered(self, guardian_cls, wash_cls, vault_cls, rag_cls) -> None:
        """provider='SKYNET' not in enum → dead-letter."""
        guardian_cls.evaluate_arrival.return_value = None
        bad_arrival = _valid_arrival({"provider": "SKYNET"})

        env = {
            "AGENT_REGISTRY_PATH": str(self.base / "registry"),
            "ARRIVALS_PATH":       str(self.base / "incoming"),
            "DEAD_LETTER_PATH":    str(self.base / "dead_letter"),
            "TASK_QUEUE_PATH":     str(self.base / "tasks"),
            "AUDIT_LOG_PATH":      str(self.base / "audit" / "audit.jsonl"),
        }
        with patch.dict("os.environ", env, clear=False):
            from main import MagneticStemRuntime
            runtime = MagneticStemRuntime()
            runtime.boot()
            path = self.base / "incoming" / "bad_provider.json"
            path.write_text(json.dumps(bad_arrival), encoding="utf-8")
            runtime.handle_arrival(path)

        dead_files = list((self.base / "dead_letter").glob("dead-schema_gate-*.json"))
        self.assertGreater(len(dead_files), 0)


# ─────────────────────────────────────────────
# 3. Quarantine flow
# ─────────────────────────────────────────────

class TestQuarantineFlow(TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        for d in ("registry", "incoming", "washed", "quarantine", "dead_letter", "tasks", "audit"):
            (self.base / d).mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.temp.cleanup()

    @patch("main.RAGIndexer")
    @patch("main.VaultClient")
    @patch("main.WashRuntime")
    @patch("main.GuardianBridge")
    def test_guardian_quarantine_blocks_registration(self, guardian_cls, wash_cls, vault_cls, rag_cls) -> None:
        """Guardian returns QUARANTINE → arrival goes to quarantine, NOT registry."""
        guardian_cls.evaluate_arrival.return_value = {
            "allowed":        False,
            "verdict":        "QUARANTINE",
            "risk_score":     0.88,
            "blocking_agent": "ThreatDetector",
            "reason":         "injection pattern detected",
            "task_hash":      "deadbeef1234",
        }

        wash = wash_cls.from_env.return_value
        wash.quarantine.return_value = self.base / "quarantine" / "quarantine-200-0.json"

        env = {
            "AGENT_REGISTRY_PATH": str(self.base / "registry"),
            "ARRIVALS_PATH":       str(self.base / "incoming"),
            "QUARANTINE_PATH":     str(self.base / "quarantine"),
            "DEAD_LETTER_PATH":    str(self.base / "dead_letter"),
            "TASK_QUEUE_PATH":     str(self.base / "tasks"),
            "AUDIT_LOG_PATH":      str(self.base / "audit" / "audit.jsonl"),
        }
        with patch.dict("os.environ", env, clear=False):
            from main import MagneticStemRuntime
            runtime = MagneticStemRuntime()
            runtime.boot()
            path = self.base / "incoming" / "threat.json"
            path.write_text(json.dumps(_valid_arrival({"threat_level": "HIGH"})), encoding="utf-8")
            runtime.handle_arrival(path)

        # Registry should be empty
        reg_file = self.base / "registry" / "agents_live.json"
        data = json.loads(reg_file.read_text(encoding="utf-8"))
        self.assertEqual(len(data["agents"]), 0)

        # quarantine() should have been called
        wash.quarantine.assert_called_once()


# ─────────────────────────────────────────────
# 4. Dead-letter handler
# ─────────────────────────────────────────────

class TestDeadLetterHandler(TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_record_and_list(self) -> None:
        with patch.dict("os.environ", {"DEAD_LETTER_PATH": str(self.base / "dl")}):
            from dead_letter_handler import DeadLetterHandler
            dlh = DeadLetterHandler()
            dlh.record_failure(
                source_path="/data/incoming/test.json",
                payload={"assigned_id": 1},
                error="schema_validation: missing 'provider'",
                stage="schema_gate",
            )
            records = dlh.list_dead_letters()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["stage"], "schema_gate")
        self.assertIn("schema_validation", records[0]["error"])


# ─────────────────────────────────────────────
# 5. Audit logger chain integrity
# ─────────────────────────────────────────────

class TestAuditLoggerChain(TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_chain_is_intact_after_writes(self) -> None:
        log_path = self.base / "audit.jsonl"
        with patch.dict("os.environ", {"AUDIT_LOG_PATH": str(log_path)}):
            from audit_logger import AuditLogger
            al = AuditLogger(log_path=log_path)
            al.log("boot",             stage="startup",    result="booting")
            al.log("arrival_validated", stage="schema_gate", result="OK",      agent_id=1)
            al.log_transition(1, "ARRIVAL", "DORMANT", "wash_complete", "abc123")
            al.log("task_routed",      stage="routing",    result="running",   agent_id=1)

        intact, broken_line = AuditLogger.verify_chain(log_path)
        self.assertTrue(intact, f"Chain broken at line {broken_line}")

    def test_tampered_entry_breaks_chain(self) -> None:
        log_path = self.base / "audit.jsonl"
        with patch.dict("os.environ", {"AUDIT_LOG_PATH": str(log_path)}):
            from audit_logger import AuditLogger
            al = AuditLogger(log_path=log_path)
            al.log("boot",  stage="startup", result="booting")
            al.log("event", stage="test",    result="OK", agent_id=42)

        # Tamper with the first line
        lines = log_path.read_text(encoding="utf-8").splitlines()
        entry = json.loads(lines[0])
        entry["result"] = "TAMPERED"     # change result
        lines[0] = json.dumps(entry)
        log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        from audit_logger import AuditLogger
        intact, broken_line = AuditLogger.verify_chain(log_path)
        self.assertFalse(intact)
        self.assertEqual(broken_line, 1)


# ─────────────────────────────────────────────
# 6. Vault client: HMAC + nonce replay
# ─────────────────────────────────────────────

class TestVaultClientHardening(TestCase):
    def test_hmac_signature_is_deterministic(self) -> None:
        with patch.dict("os.environ", {
            "VAULT_URL": "", "VAULT_TOKEN": "", "IAIA_HMAC_SECRET": "test_secret"
        }):
            from vault_client import VaultClient
            vc = VaultClient(vault_url="", vault_token="", hmac_secret="test_secret")
            body = b'{"test": "payload"}'
            sig1 = vc._sign(body)
            sig2 = vc._sign(body)
        self.assertEqual(sig1, sig2)
        self.assertNotEqual(sig1, "unsigned")

    def test_nonce_replay_rejected(self) -> None:
        from vault_client import VaultClient
        VaultClient._nonce_cache = set()
        VaultClient._nonce_cache_lock = __import__("threading").Lock()

        nonce = "aabbccddeeff0011"
        ts    = int(time.time())

        # First use: accepted
        result1 = VaultClient.verify_incoming_nonce(nonce, ts)
        # Second use: rejected
        result2 = VaultClient.verify_incoming_nonce(nonce, ts)

        self.assertTrue(result1)
        self.assertFalse(result2)

    def test_stale_timestamp_rejected(self) -> None:
        from vault_client import VaultClient
        VaultClient._nonce_cache = set()
        VaultClient._nonce_cache_lock = __import__("threading").Lock()

        stale_ts = int(time.time()) - 600  # 10 minutes ago
        result = VaultClient.verify_incoming_nonce("freshnonceXXX", stale_ts)
        self.assertFalse(result)


# ─────────────────────────────────────────────
# 7. Wash runtime: HMAC seal + hardening score
# ─────────────────────────────────────────────

class TestWashRuntimeHardening(TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        for d in ("washed", "quarantine"):
            (self.base / d).mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_hmac_seal_requires_secret(self) -> None:
        with patch.dict("os.environ", {
            "IAIA_HMAC_SECRET": "my_test_secret",
            "WASHED_PATH":      str(self.base / "washed"),
            "QUARANTINE_PATH":  str(self.base / "quarantine"),
        }):
            from wash_runtime import WashRuntime
            wr = WashRuntime(
                pipeline_path=Path("/nonexistent"),
                incoming_dir=self.base,
                washed_dir=self.base / "washed",
                quarantine_dir=self.base / "quarantine",
                hmac_secret="my_test_secret",
            )
            result = wr.process_arrival(_valid_arrival())

        # Seal must be a hex string
        self.assertIsInstance(result["capsule_seal"], str)
        self.assertEqual(len(result["capsule_seal"]), 64)  # SHA-256 hex
        # Seal must include DOI
        self.assertEqual(result["capsule_doi"], "10.5281/zenodo.18910246")

    def test_hardening_score_high_threat_penalised(self) -> None:
        from wash_runtime import WashRuntime
        score_low  = WashRuntime._compute_hardening_score(_valid_arrival({"threat_level": "LOW"}))
        score_high = WashRuntime._compute_hardening_score(_valid_arrival({"threat_level": "HIGH"}))
        self.assertGreater(score_low, score_high)

    def test_hardening_score_trusted_provider_bonus(self) -> None:
        from wash_runtime import WashRuntime
        score_brev    = WashRuntime._compute_hardening_score(_valid_arrival({"provider": "brev"}))
        score_unknown = WashRuntime._compute_hardening_score(_valid_arrival({"provider": "unknown"}))
        self.assertGreaterEqual(score_brev, score_unknown)

    def test_quarantine_writes_file_atomically(self) -> None:
        with patch.dict("os.environ", {"IAIA_HMAC_SECRET": "secret"}):
            from wash_runtime import WashRuntime
            wr = WashRuntime(
                pipeline_path=Path("/nonexistent"),
                incoming_dir=self.base,
                washed_dir=self.base / "washed",
                quarantine_dir=self.base / "quarantine",
                hmac_secret="secret",
            )
            out_path = wr.quarantine(_valid_arrival(), reason="test_quarantine")

        self.assertTrue(out_path.exists())
        data = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(data["quarantine_reason"], "test_quarantine")
        self.assertIn("capsule_seal", data)


# ─────────────────────────────────────────────
# 8. Task router: priority ordering
# ─────────────────────────────────────────────

class TestTaskRouterPriority(TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        (self.base / "tasks").mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_critical_task_sorts_before_low(self) -> None:
        with patch.dict("os.environ", {"TASK_QUEUE_PATH": str(self.base / "tasks")}):
            from task_router import RoutedTask
            import time
            t_low = RoutedTask(
                task_id="low-1", agent_id=1, task_type="test",
                priority="low", payload={}, queued_at=time.time(),
            )
            t_crit = RoutedTask(
                task_id="crit-1", agent_id=2, task_type="test",
                priority="critical", payload={}, queued_at=time.time(),
            )
        # critical._priority_key (0) < low._priority_key (3)
        self.assertLess(t_crit._priority_key, t_low._priority_key)

    def test_submit_from_event(self) -> None:
        with patch.dict("os.environ", {"TASK_QUEUE_PATH": str(self.base / "tasks")}):
            from task_router import TaskRouter
            metrics = MagicMock()
            router  = TaskRouter(metrics=metrics)
            router.submit_from_event("agent_registered", {
                "agent_id": 99, "priority": "high", "name": "TestAgent"
            })
        metrics.inc.assert_called_with("tasks_queued")


# ─────────────────────────────────────────────
# 9. Guardian bridge: passthrough mode
# ─────────────────────────────────────────────

class TestGuardianBridgePassthrough(TestCase):
    def test_passthrough_when_guardian_unavailable(self) -> None:
        """If iAiA Guardian import fails, bridge returns None (allow all)."""
        import importlib
        import sys

        # Force guardian unavailable
        with patch.dict(sys.modules, {"iaia_guardian": None}):
            if "guardian_bridge" in sys.modules:
                del sys.modules["guardian_bridge"]
            # Re-import with guardian mocked as unavailable
            import guardian_bridge
            guardian_bridge._GUARDIAN_AVAILABLE = False
            guardian_bridge.GuardianBridge._supervisor = None

            result = guardian_bridge.GuardianBridge.evaluate_arrival(_valid_arrival())

        self.assertIsNone(result)  # passthrough = None


# ─────────────────────────────────────────────
# 10. Metrics increments
# ─────────────────────────────────────────────

class TestMetricsIncrements(TestCase):
    def test_metrics_inc(self) -> None:
        from metrics_server import RuntimeMetrics
        m = RuntimeMetrics()
        m.inc("arrivals_seen")
        m.inc("arrivals_seen")
        m.inc("agents_registered", 5)
        snap = m.snapshot()
        self.assertEqual(snap["arrivals_seen"],     2)
        self.assertEqual(snap["agents_registered"], 5)

    def test_metrics_set(self) -> None:
        from metrics_server import RuntimeMetrics
        m = RuntimeMetrics()
        m.set("runtime_status", "running")
        self.assertEqual(m.snapshot()["runtime_status"], "running")
