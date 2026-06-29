# DUAL_BRAIN.md — Owl + RAG Coordinator

Two specialised reasoning surfaces, one query envelope.
The Coordinator routes, fuses, and seals. Nothing more.

## Why two brains

A single LLM-with-RAG conflates two distinct reasoning modes:

- **Structured / ontological** — relationships, hierarchies, invariants. The
  PYR_33 lattice, QDP triad, evidence chains. Deterministic, auditable,
  refusal-capable.
- **Semantic / retrieval** — embeddings, fuzzy recall, agentic search,
  generative synthesis. Probabilistic, broad, fast.

Trying to do both in one prompt produces brittle answers: either too rigid
to retrieve novel context, or too fluid to honour the lattice. Splitting
them lets each specialise.

## Architecture

```
                    ┌──────────────────────────┐
                    │       Coordinator        │
                    │  /v1/query  /health      │
                    │  fusion + QDP seal       │
                    └────┬─────────────────┬───┘
                         │                 │
              structured │                 │ semantic
                         ▼                 ▼
              ┌──────────────────┐  ┌─────────────────┐
              │   Owl Brain      │  │   RAG Brain     │
              │  ontology graph  │  │  vector store   │
              │  PYR_33 lattice  │  │  agentic loop   │
              │  rules engine    │  │  generator      │
              └──────────────────┘  └─────────────────┘
```

Both brains are independent services with `/health` per CLAUDE.md.
Either can run on Brev compute or locally.
The Coordinator never reasons — it routes.

## Query Envelope

```json
{
  "query_id": "qry_<ulid>",
  "text": "...",
  "facet_hint": "F1.T2",
  "fusion_policy": "weighted",
  "weights": {"owl": 0.6, "rag": 0.4},
  "max_latency_ms": 4000,
  "require_seal": true
}
```

Both brains accept this envelope, return their result, and the Coordinator
fuses according to `fusion_policy`.

## Fusion Policies

| Policy        | Behaviour                                                     |
| ------------- | ------------------------------------------------------------- |
| `weighted`    | Both brains run in parallel; results blended by `weights`.    |
| `owl_first`   | Owl runs; RAG only fires if Owl returns confidence < threshold. |
| `rag_first`   | RAG runs; Owl validates the answer against the lattice.       |
| `parallel`    | Both run, both results returned unfused (caller decides).     |

Default is `weighted` with `{owl: 0.5, rag: 0.5}`.

## Owl Brain — what it owns

- The PYR_33 facet lattice (F1–F3 × T1–T3)
- Ontology graph: entities, relationships, invariants
- Rules engine: refusals, gating, audit triggers
- ORCID + patent + provenance anchors
- Returns: `{answer, facet, confidence, citations[], invariants_checked[]}`

If you can name it `F<x>.T<y>`, Owl owns it.

## RAG Brain — what it owns

- Vector store (embeddings of code, docs, transcripts, prior runs)
- Agentic retrieval loop (multi-hop, tool-calling)
- Generative synthesis on retrieved context
- Returns: `{answer, sources[], confidence, retrieval_trace[]}`

If you can ask it as natural language and expect prose back, RAG owns it.

## Coordinator — what it owns

- Request validation (envelope schema)
- Routing per `fusion_policy`
- Result fusion + reconciliation
- QDP sealing (SHA-256 / SHA-512 / SHA3-256 / SHA3-512) of every sealed response
- Audit log emission per CLAUDE.md
- Refusal pass-through (Owl can veto a RAG answer)

The Coordinator does not run inference. If it starts reasoning, it has
exceeded its scope.

## QDP Seal

Every response with `require_seal: true` is sealed before return:

```
seal = {
  "qdp_version": "1.0.0",
  "sha256":  ...,
  "sha512":  ...,
  "sha3_256": ...,
  "sha3_512": ...,
  "facet": "F2.T2",
  "ts_iso": "..."
}
```

Sealed responses are immutable evidence per the EU AI Act audit trail.

## Endpoints (when implemented)

| Service     | Port | Endpoint                  | Method |
| ----------- | ---- | ------------------------- | ------ |
| Coordinator | 8100 | `/health`                 | GET    |
| Coordinator | 8100 | `/v1/query`               | POST   |
| Coordinator | 8100 | `/v1/seal/{query_id}`     | GET    |
| Owl Brain   | 8101 | `/health`                 | GET    |
| Owl Brain   | 8101 | `/v1/owl/query`           | POST   |
| RAG Brain   | 8102 | `/health`                 | GET    |
| RAG Brain   | 8102 | `/v1/rag/query`           | POST   |

All env-driven via `.env` (see `.env.example`). No URLs hardcoded.

## What is intentionally not in scope

- "Hive mind" / collective consciousness — not an engineering concept.
- "Analog → superposition" — not a real transform; we ship classical compute.
- Cross-language swarm (Python/C++/Rust) — only if a profiled bottleneck
  justifies it. No premature polyglot. Start in one language, measure, then
  decide.
- Direct WebSocket from this repo to Brev — the gateway client lives in the
  Brev workspace, not here. This repo defines the *contracts* it must obey.

## Open questions before service code is written

1. What inference runtime runs on Brev env `l65ah6gle` — NIM, vLLM, raw
   transformers, kernel gateway?
2. Which language stack for each brain? (Default proposal: Python for both,
   FastAPI, until profiling says otherwise.)
3. Where does the vector store live — Brev volume, Pinecone, local FAISS?
4. Auth model between Coordinator and brains — mTLS, shared secret,
   nothing-for-now-on-localhost?

Answer these and I'll generate the service scaffolds.

## Cross-References

- Identity continuity: `SOUL.md`
- Visual DNA: `SUBSURFACE.md`
- Structural lattice: `PYR_33.md`
- Image production: `NANO_BANANA.md`
- Operating constraints: `CLAUDE.md`
- Patent: PCT/EP2025/080977 · US 19/541,276
- ORCID anchors: 0009-0001-9561-5483 · 0009-0003-6808-9697 · 0009-0003-9584-1741
