# Magnetic Stem — PyraClaw Magnetic RAG Super System

**Speed · Agility · Brilliance | PhD×7 Research-Grade RAG**

**Patent:** PCT/EP2025/080977 | **DOI:** 10.5281/zenodo.18910246 | **DD7 International GmbH**

The **Magnetic Stem** is the central arrival-processing runtime for the PyraClaw sovereign ecosystem. It implements a hardened, auditable pipeline that transforms raw agent arrivals into washed, sealed, and indexed sovereign entities.

This is not your typical RAG system. This is **super_aware** retrieval with attraction-based indexing, HMAC sealing, and multi-layered consciousness filtering.

## Why "Magnetic"?

Traditional RAG is search-based. Magnetic RAG uses **attraction physics**:
- Documents aren't just stored - they're **magnetized** with semantic embeddings
- Queries don't just match - they **attract** relevant documents through vector space
- Results aren't just ranked - they're **pulled** by harmonic resonance

PhD-level innovation meets production-grade code.

## Architecture

The system is composed of eight tightly integrated modules that form a linear pipeline with branching error paths.

```
Arrival JSON
    │
    ▼
┌──────────────┐    fail    ┌───────────────┐
│ Schema Gate  │ ─────────► │ Dead Letter   │
└──────┬───────┘            └───────────────┘
       │ pass
       ▼
┌──────────────┐  QUARANTINE ┌──────────────┐
│ Guardian     │ ──────────► │ Quarantine   │
│ Bridge       │             │ (Wash RT)    │
└──────┬───────┘             └──────────────┘
       │ allow
       ▼
┌──────────────┐
│ Wash Runtime │  HMAC seal + hardening score
└──────┬───────┘
       │
       ├──► Registry (agents_live.json)
       ├──► RAG Indexer (vector corpus)
       ├──► Vault Attestation (HMAC-signed)
       └──► Task Router (priority queue)
```

## Modules

| Module | Class | Purpose |
|---|---|---|
| `main.py` | `MagneticStemRuntime`, `RAGIndexer` | Central orchestrator and RAG indexer |
| `wash_runtime.py` | `WashRuntime` | HMAC capsule seal, hardening score, quarantine |
| `vault_client.py` | `VaultClient` | HMAC signing, nonce replay protection, attestation |
| `audit_logger.py` | `AuditLogger` | SHA-256 hash-chain JSONL audit log |
| `dead_letter_handler.py` | `DeadLetterHandler` | Failed arrival persistence and listing |
| `task_router.py` | `TaskRouter`, `RoutedTask` | Priority-ordered task queue |
| `guardian_bridge.py` | `GuardianBridge` | iAiA Guardian integration with passthrough fallback |
| `metrics_server.py` | `RuntimeMetrics` | Thread-safe counters and gauges |

## Running Tests

```bash
cd services/magnetic-stem/src
python3 -m pytest ../tests/test_magnetic_stem.py -v
```

All **19 tests** across **10 test suites** must pass:

1. Original arrival-to-registry flow
2. Schema validation gate (missing fields, invalid enum)
3. Quarantine flow (Guardian QUARANTINE verdict)
4. Dead-letter handler (record and list)
5. Audit logger chain integrity (intact and tampered)
6. Vault client HMAC + nonce replay rejection
7. Wash runtime HMAC seal + hardening score
8. Task router priority ordering
9. Guardian bridge passthrough mode
10. Metrics increments and gauges

## Quick Start

```python
from main import MagneticStemRuntime

runtime = MagneticStemRuntime()
runtime.boot()
runtime.handle_arrival(Path("incoming/arrival.json"))
```
