# PyraClaw Access Control Policy
## Brev Environment: 40g7ulmt2

**Document Version:** 1.0.0
**Last Updated:** 2026-05-08
**Environment ID:** 40g7ulmt2
**Organization:** org-37L5GKY1mkuxGDVvutsugq3Kix1
**Patent:** PCT/EP2025/080977 | US 19/541,276
**Sovereign Owner:** Byron Callaghan (ORCID: 0009-0001-9561-5483)

---

## 1. Overview

This document defines the access control policy for PyraClaw Brev environment `40g7ulmt2`, configured for access control and security testing with sovereign-grade protection.

### 1.1 Security Template
- **Template:** MINTED_GREEN (clean, evidence-backed, production-grade)
- **Style:** SURGICAL (zero bloat, every endpoint justified)
- **Security Profile:** sovereign_guard

### 1.2 Environment Specification
- **GPU:** NVIDIA A6000 (48GB VRAM)
- **Machine:** hyperstack_A6000
- **CPU:** AMD Threadripper PRO 64 (64 cores / 128 threads)
- **RAM:** 192 GB DDR5 ECC
- **Disk:** 54 TB
- **Purpose:** Access control and security testing

---

## 2. Authentication & Authorization

### 2.1 ORCID-Gated Access
All protected operations require ORCID-based authentication:

- **Sovereign Owner:** Byron Callaghan
- **ORCID:** 0009-0001-9561-5483
- **Authority Level:** ROOT (all operations authorized)

Protected operations include:
- Modifying QDP configuration
- Disabling QDP sealing
- Bypassing RSFS gate
- Modifying RSFS thresholds
- Disabling compliance frameworks
- Deleting evidence records
- Modifying audit logs
- Changing sovereign owner
- Deploying without gate approval
- Disabling monitoring
- Modifying network policies
- Exporting source code
- Transferring intellectual property

### 2.2 Port Guard (5-DIP SHA Protection)
All exposed ports are protected by 5-DIP SHA authentication:

**Protected Ports:**
- **7777:** portboss (Command & Control) - Max 5 knocks/min
- **8888:** jupyter (Notebook Access) - Max 10 knocks/min
- **9090:** sovereign-guard (Root Authority) - Max 3 knocks/min
- **19000-19002:** nemoclaw-* (GPU Inference) - Max 20 knocks/min

**5-DIP SHA Stack:**
1. **DIP-1:** SHA-256 (NIST baseline)
2. **DIP-2:** SHA-384 (gateway hash)
3. **DIP-3:** SHA3-256 (quantum-ready)
4. **DIP-4:** BLAKE2b (speed + security)
5. **DIP-5:** SHA-512 (sovereign maximum)

All five DIPs must validate for port access to be granted.

---

## 3. Cryptographic Evidence Sealing

### 3.1 QDP (Quadruple-Dipped Protocol)
**Status:** MANDATORY (cannot be disabled)

Every evidence record is sealed with four cryptographic hashes:
1. SHA-256 (NIST FIPS 180-4)
2. SHA-512 (doubled digest)
3. SHA3-256 (Keccak, quantum-ready)
4. SHA3-512 (sovereign maximum)

**Validation Rule:** All four hashes must match. One failure = full rejection.

### 3.2 Evidence Capsule Requirements
Every AI output must include:
- QDP 4-layer hash seal
- Agent execution trace
- Route map through neural mesh
- Rationale and decision logic
- RSFS scores (8 dimensions)
- Compliance framework attestations
- Timestamp (ISO 8601 UTC)
- Sovereign owner attribution

---

## 4. Compliance Frameworks

### 4.1 Mandatory Frameworks
All frameworks are mandatory and enforced at runtime:

| Framework | Version | Status | Enforced |
|-----------|---------|--------|----------|
| EU AI Act | 2024/1689 | ACTIVE | ✓ |
| SOC 2 Type II | 2017 | ACTIVE | ✓ |
| SOC 3 | 2017 | ACTIVE | ✓ |
| GDPR | 2016/679 | ACTIVE | ✓ |
| ISO 27001 | 2022 | ACTIVE | ✓ |
| PRINCE2 Agile | 6th/2018 | ACTIVE | ✓ |

### 4.2 SOC 2 Trust Service Criteria
Nine common criteria (CC1-CC9) are implemented:
- CC1: Control Environment (Freedom Engine 7-axiom governance)
- CC2: Communication and Information (44-channel neural mesh with QDP)
- CC3: Risk Assessment (RSFS 8-dimension scoring)
- CC4: Monitoring Activities (Prometheus + Grafana + OTel)
- CC5: Control Activities (Deploy Gate canary + rollback)
- CC6: Logical and Physical Access Controls (Zero-trust + ORCID-gated)
- CC7: System Operations (Docker health checks, circuit breakers)
- CC8: Change Management (PRINCE2 stage gates + Agile sprints)
- CC9: Risk Mitigation (5-gate compliance protocol, fail-closed)

### 4.3 GDPR Data Protection Controls
Nine key controls implemented:
- Article 5(1)(a): Lawfulness, fairness and transparency
- Article 5(1)(b): Purpose limitation
- Article 5(1)(c): Data minimisation
- Article 5(1)(d): Accuracy
- Article 5(1)(e): Storage limitation
- Article 5(1)(f): Integrity and confidentiality
- Article 25: Data protection by design and by default
- Article 30: Records of processing activities
- Article 35: Data protection impact assessment

### 4.4 EU AI Act High-Risk Requirements
Seven key requirements implemented:
- Article 9: Risk management system
- Article 10: Data and data governance
- Article 11: Technical documentation
- Article 12: Record-keeping
- Article 13: Transparency and provision of information
- Article 14: Human oversight
- Article 15: Accuracy, robustness and cybersecurity

---

## 5. RSFS (Recursive Self-Feedback Scoring)

### 5.1 Eight-Dimensional Scoring
All outputs are scored across eight dimensions:

| Dimension | Threshold | Purpose |
|-----------|-----------|---------|
| Correctness | ≥ 0.85 | Factual accuracy, technical correctness |
| Alignment | ≥ 0.88 | Alignment with requirements and intent |
| Stability | ≥ 0.82 | System stability, no regressions |
| UI Integrity | ≥ 0.80 | User interface consistency and quality |
| Deploy Readiness | ≥ 0.78 | Production deployment preparedness |
| Evidence Quality | ≥ 0.85 | Documentation and audit trail completeness |
| Security Posture | ≥ 0.90 | Security best practices, vulnerability-free |
| Compliance Gate | ≥ 0.80 | Regulatory compliance adherence |

### 5.2 Gate Logic
- **PASS:** All dimensions meet threshold
- **HOLD:** Some dimensions within 10% of threshold (requires human review)
- **FAIL:** One or more dimensions significantly below threshold

**Override Policy:** RSFS gate cannot be overridden by any agent. Only the sovereign owner (ORCID: 0009-0001-9561-5483) can authorize gate exceptions.

---

## 6. Network Security

### 6.1 Zero-Trust Architecture
- All service-to-service communication requires authentication
- Network policies enforce least-privilege access
- No implicit trust between services
- Every request is verified and logged

### 6.2 Exposed Services
Only the following services are exposed externally:
- Mission Control (port 3000) - Dashboard UI
- NemoClaw Router (port 19080) - Load balancer (authenticated)
- Jupyter Lab (port 8888) - Notebook access (5-DIP protected)

All other services operate within the internal network mesh.

---

## 7. Audit & Monitoring

### 7.1 Sovereign Guard Audit Log
Every action is logged by the Sovereign Guard:
- Action type and timestamp
- Actor (agent ID or ORCID)
- Payload hash (QDP sealed)
- Result (allowed/blocked)
- Guard ID for traceability

### 7.2 WISeer Tattoo Interface (WTi)
Port Guard implements WISeer:
- Every error becomes a "scar"
- Every scar extracts wisdom
- Wisdom feeds back into security posture
- Battle-tested, dark web validated

### 7.3 Evidence Ledger
Permanent, immutable record of all:
- AI processing activities
- Compliance attestations
- Security events
- Human oversight decisions
- Gate approvals/rejections

---

## 8. Incident Response

### 8.1 Automated Responses
- **Rate Limit Exceeded:** Temporary IP block (exponential backoff)
- **5-DIP Validation Failure:** Access denied + WISeer scar logged
- **RSFS FAIL:** Deployment blocked, human review required
- **Compliance Violation:** Circuit breaker triggered, system halt

### 8.2 Human Oversight Triggers
- RSFS gate HOLD status
- Repeated authentication failures
- Anomalous port access patterns
- Compliance framework warnings

### 8.3 Escalation Path
1. **Level 1 (Automated):** Port Guard / Sovereign Guard blocks action
2. **Level 2 (System):** Circuit breaker triggers, operations paused
3. **Level 3 (Human):** Sovereign owner notification (ORCID: 0009-0001-9561-5483)

---

## 9. Deployment & Change Management

### 9.1 Deploy Gate
All deployments pass through multi-stage gate:
1. RSFS scoring (8 dimensions)
2. Compliance framework checks
3. QDP evidence capsule generation
4. Canary deployment (5% traffic)
5. Full promotion (if metrics pass)

### 9.2 Rollback Policy
- Automatic rollback on:
  - Error rate > 5%
  - Latency increase > 50%
  - RSFS score drop > 0.10
  - Compliance violation detected

### 9.3 Change Evidence
Every change requires:
- PRINCE2 stage gate approval
- Agile sprint review
- QDP-sealed evidence capsule
- Human oversight sign-off (for high-risk changes)

---

## 10. No Overclaiming

This access control policy implements:
- ✓ Running code with verifiable behavior
- ✓ Industry-standard cryptographic protocols
- ✓ Regulatory compliance frameworks
- ✓ Evidence-based audit trails

This policy does NOT claim:
- ✗ Absolute security (no system is 100% secure)
- ✗ Quantum computing capabilities beyond SHA3 readiness
- ✗ AI consciousness or sentience
- ✗ Capabilities beyond what the code implements

---

## 11. Policy Review & Updates

- **Review Frequency:** Quarterly
- **Update Authority:** Sovereign owner (ORCID: 0009-0001-9561-5483)
- **Version Control:** Git-tracked with QDP sealing
- **Audit Trail:** Every change logged in Evidence Ledger

---

## 12. Contact & Authorization

**For access requests or policy questions:**
- **Sovereign Owner:** Byron Callaghan (Lord B)
- **ORCID:** 0009-0001-9561-5483
- **Organization:** DD7 International GmbH
- **Patent:** PCT/EP2025/080977 | US 19/541,276

**Brev Environment:**
- **Environment ID:** 40g7ulmt2
- **Organization:** org-37L5GKY1mkuxGDVvutsugq3Kix1
- **URL:** https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/40g7ulmt2

---

*This policy is QDP-sealed and compliance-audited.*
*DD7 International GmbH | Byron Callaghan (Lord B) + Jan Esderts*
