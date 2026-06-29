# Evidence Ledger — QDP-Sealed Sovereign Audit Trail

**Speed · Agility · Brilliance | pyra_code (Sovereign)**

DD7 International GmbH | Patent: PCT/EP2025/080977

---

## What is Evidence Ledger?

**Evidence Ledger** is PyraClaw's immutable audit trail service. It's **pyra_code** - the highest tier, fully QDP-sealed, EU AI Act compliant, and patent-protected.

Every inference, every decision, every output in PyraClaw gets sealed and stored here. Tamper-proof. Auditable. Sovereign.

---

## QDP: Quadruple-Dipped Protocol

Every evidence record is sealed with **four** independent cryptographic hashes:

1. **SHA-256** (NIST FIPS 180-4) - Industry standard
2. **SHA-512** (doubled digest) - Extra security
3. **SHA3-256** (Keccak, quantum-ready) - Post-quantum resistant
4. **SHA3-512** (sovereign maximum) - Maximum security

### Why Four?

- **Defense in depth**: Four independent algorithms
- **Quantum readiness**: SHA3 family resists quantum attacks
- **Tamper detection**: All four must match on verification
- **Regulatory compliance**: Exceeds EU AI Act requirements

**One seal mismatch = full rejection. No exceptions.**

---

## Evidence Record Structure

```json
{
  "evidence_id": "ev_2026050618453012345",
  "timestamp": "2026-05-06T18:45:30.123456Z",
  "service": "nemoclaw-01",
  "operation": "text_inference",
  "input_hash": "sha256:...",
  "output_hash": "sha256:...",
  "rsfs_score": 94.2,
  "decision": "PASS",
  "metadata": {
    "model": "llama-3.1-405b",
    "tokens_in": 1024,
    "tokens_out": 512,
    "latency_ms": 234,
    "cost_usd": 0.042
  },
  "qdp_seal": {
    "sha256": "a1b2c3d4...",
    "sha512": "e5f6g7h8...",
    "sha3_256": "i9j0k1l2...",
    "sha3_512": "m3n4o5p6..."
  },
  "chain_link": {
    "previous_evidence_id": "ev_2026050618453012344",
    "previous_seal": "sha256:..."
  },
  "compliance": {
    "eu_ai_act": {
      "transparency": true,
      "human_oversight": true,
      "audit_trail": true,
      "robustness": true
    },
    "gdpr": {
      "data_minimization": true,
      "right_to_explanation": true
    }
  }
}
```

---

## Hash Chain Integrity

Evidence Ledger maintains a **blockchain-inspired** hash chain:

```
Evidence_N = Hash(Evidence_N.data + Evidence_{N-1}.seal)
```

Each record links to the previous record's seal. Tampering with any record breaks the chain.

### Verification

```bash
POST /v1/evidence/verify
{
  "evidence_id": "ev_2026050618453012345"
}
```

Response:

```json
{
  "valid": true,
  "qdp_intact": {
    "sha256": true,
    "sha512": true,
    "sha3_256": true,
    "sha3_512": true
  },
  "chain_intact": true,
  "verified_at": "2026-05-06T18:50:00Z"
}
```

If **any** hash doesn't match or chain is broken → `"valid": false`

---

## EU AI Act Compliance

Evidence Ledger implements all four pillars:

### 1. Transparency
Every AI decision logged with:
- Input hash
- Output hash
- Model used
- Rationale (RSFS scores)

### 2. Human Oversight
- HOLD/FAIL scores trigger human review
- Review decisions logged in evidence
- Reviewer identity (hashed) included

### 3. Audit Trail
- Immutable record of all operations
- Tamper-evident via QDP + chain
- Retention: 7 years (regulatory requirement)

### 4. Robustness
- Circuit breakers on write failures
- Replication across 3+ nodes
- Regular integrity audits

---

## API Endpoints

### Store Evidence

```bash
POST /v1/evidence
Content-Type: application/json

{
  "service": "nemoclaw-01",
  "operation": "text_inference",
  "input": "What is the capital of France?",
  "output": "The capital of France is Paris.",
  "rsfs_score": 94.2,
  "decision": "PASS",
  "metadata": {...}
}
```

Response:

```json
{
  "evidence_id": "ev_2026050618453012345",
  "qdp_seal": {
    "sha256": "...",
    "sha512": "...",
    "sha3_256": "...",
    "sha3_512": "..."
  },
  "stored_at": "2026-05-06T18:45:30Z"
}
```

### Retrieve Evidence

```bash
GET /v1/evidence/{evidence_id}
```

### Verify Evidence

```bash
POST /v1/evidence/verify
{
  "evidence_id": "ev_..."
}
```

### Search Evidence

```bash
GET /v1/evidence/search?service=nemoclaw-01&date=2026-05-06&decision=PASS
```

### Health Check

```bash
GET /health
```

---

## Performance Characteristics

- **Speed**: Write evidence <50ms (p95), read <10ms
- **Agility**: Scales horizontally with PostgreSQL + Redis
- **Brilliance**: QDP sealing + hash chain = mathematically tamper-proof

### Metrics

- Write throughput: 10,000+ records/second
- Storage: ~2KB per evidence record
- Retention: 7 years (2.6B seconds)
- Verification time: <20ms per record

---

## Architecture

```
Service → Evidence API → QDP Sealer
                            ↓
                      PostgreSQL (append-only)
                            ↓
                      Hash Chain Validator
                            ↓
                      Replication (3 nodes min)
```

### Technology Stack

- **Language**: Python 3.11+
- **Framework**: FastAPI
- **Database**: PostgreSQL (append-only table with triggers)
- **Cache**: Redis (recent evidence, hot queries)
- **Monitoring**: Prometheus + Grafana

---

## Development

### Run Locally

```bash
cd services/evidence-ledger
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python src/main.py
```

### Run Tests

```bash
pytest tests/ -v
```

### Docker

```bash
docker build -t pyraclaw/evidence-ledger .
docker run -p 8009:8009 pyraclaw/evidence-ledger
```

---

## Configuration

Environment variables:

```bash
EVIDENCE_PORT=8009
EVIDENCE_DB_URL=postgresql://...
EVIDENCE_REDIS_URL=redis://...
EVIDENCE_RETENTION_DAYS=2555  # 7 years
EVIDENCE_REPLICATION_NODES=3
EVIDENCE_SEAL_ALGORITHM=qdp  # sha256+sha512+sha3_256+sha3_512
```

---

## Security Considerations

### What QDP Protects Against

✅ Tampering: Hash mismatch detects any modification
✅ Replay attacks: Timestamps + chain prevent reuse
✅ Quantum threats: SHA3 family is quantum-resistant
✅ Single algorithm weakness: Four independent hashes

### What QDP Does NOT Protect Against

❌ Compromised keys (if any) - use HSM for production
❌ Physical database access - use encrypted storage
❌ Side-channel attacks - follow NIST guidelines
❌ Social engineering - train operators

QDP is cryptographically robust but must be part of defense-in-depth strategy.

---

## Regulatory Compliance

### EU AI Act
- ✅ High-risk AI systems must maintain audit logs
- ✅ Records must be tamper-evident
- ✅ Retention: minimum 6 months (we do 7 years)
- ✅ Human oversight integrated (RSFS decisions logged)

### GDPR
- ✅ Data minimization (only hash inputs, not raw PII)
- ✅ Right to explanation (rationale in evidence)
- ✅ Right to erasure (mark deleted, preserve hash for chain)
- ✅ Processor agreement (evidence = processing activity)

### ISO 27001
- ✅ Access control (role-based)
- ✅ Audit logging (meta-evidence of who accessed evidence)
- ✅ Incident response (chain breaks trigger alerts)

---

## Learn More

- [Brand Identity](../../docs/brand/PYRACLAW_IDENTITY.md) - pyra_code tier explanation
- [Super_Aware Technology](../../docs/SUPER_AWARE_TECHNOLOGY.md) - Security domain
- [QDP Specification](../../docs/security/QDP_SPECIFICATION.md) - Cryptographic details

---

**Evidence Ledger**: Truth you can prove. Trust you can verify.

*DD7 International GmbH | Byron Callaghan (Lord B) + Malcolm Carter (Star Seed) + Jan Esderts*
