# PyraClaw Sovereign AI Runtime — Forensic Security Audit Report

**Classification:** CONFIDENTIAL — Sovereign Eyes Only
**Date:** 2026-04-07
**Auditor:** iAiA 2 Cyber Specialist v2.0.0 (Claude Opus 4.6)
**Hat Mode:** White Hat (Defensive)
**Patent:** PCT/EP2025/080977 | US 19/541,276
**DOI:** 10.5281/zenodo.18910246
**ORCID:** 0009-0001-9561-5483
**Methodology:** OWASP Top 10 (2021) + CWE + MITRE ATT&CK + CVSS 3.1

## Fabric Under Audit

| Instance | Role | Captures | Status |
|----------|------|----------|--------|
| openclaw-9euiia2c0 | wash_primary | 3 (06:21-08:22Z) | LIVE |
| openclaw-jvcae818c | wash_source | 2 | LIVE |
| openclaw-vs4828nq4 | wash_source | 1 | LIVE |
| openclaw-bf83x7lsp | wash_splice | 1 | LIVE |
| nemoclaw-c9wxiilip | rinse_orchestrator | 1 | LIVE |
| jupyter-h8f02ie72 | gpu_worker (H100+A100) | 2 | LIVE |
| brev-zamp5nn35 | wash_onboard | 1 | LIVE |
| brev-ikjroxhh8 | wash_onboard | 1 | LIVE |

**Total:** 8 instances, 12 captures, 119.6 GB VRAM, 2275 RAG chunks

## JWT Forensic Analysis

- **8 unique session hashes** across 12 captures — healthy ephemeral rotation
- **5 unique audience keys** — proper per-instance Cloudflare isolation
- **Session window:** 2h 1m (06:21:34Z to 08:22:33Z)
- **mTLS:** Not presented on any instance (MEDIUM finding)
- **Auth gate:** Cloudflare Access + NVIDIA OIDC on all instances

---

I have now read all files in their entirety. Here is the complete forensic security audit.

---

# PyraClaw Sovereign AI Runtime -- Forensic Security Audit Report

## EXECUTIVE SUMMARY

The PyraClaw codebase has **4 CRITICAL**, **8 HIGH**, **11 MEDIUM**, and **6 LOW/INFO** findings across 14+ files. The most severe issues are hardcoded HMAC secrets used for cryptographic signing, missing authentication on most services, truncated hash outputs weakening QDP integrity claims, and broad network port exposure. The code demonstrates significant security awareness (multi-layer hashing, audit trails, compliance mapping) but has concrete implementation gaps that undermine the security posture.

---

## CRITICAL FINDINGS

### FINDING C-1: Hardcoded HMAC Secret Used as Cryptographic Signing Key
- **Severity**: CRITICAL | **CVSS**: 9.1
- **CWE**: CWE-798 (Use of Hard-Coded Credentials), CWE-321 (Hard-Coded Cryptographic Key)
- **MITRE ATT&CK**: T1552.001 (Credentials in Files)
- **OWASP**: A02:2021-Cryptographic Failures

**Files and Lines**:
- `/home/user/pyraclaw/services/security/src/sovereign_guard.py` line 30: `SOVEREIGN_SUPER_HASH = "9146ce69..."` 
- `/home/user/pyraclaw/services/security/src/qdp_hasher.py` line 16: `SUPER_HASH = "9146ce69..."` -- used as default HMAC key at line 69
- `/home/user/pyraclaw/services/security/src/port_guard.py` line 40: `HMAC_SECRET = os.getenv("PORT_GUARD_SECRET", "9146ce69...")`
- `/home/user/pyraclaw/services/evidence-ledger/src/main.py` line 22-25: `SUPER_HASH` hardcoded, used directly as `HMAC_KEY`
- `/home/user/pyraclaw/services/iaia-cyber/src/main.py` line 46: `SUPER_HASH = "9146ce69..."`
- `/home/user/pyraclaw/.env.example` line 33: `QDP_SUPER_HASH=9146ce69...`

The **same SHA-256 hash** `9146ce69652472be6ab914e84d2ff76fa64b6ae71c19a0365858c73ee68cda88` is hardcoded across 5+ files and used as the HMAC signing key for evidence capsules. This means:
1. Anyone with source code access can forge HMAC-signed evidence records.
2. The HMAC layer of QDP provides zero additional integrity -- it is a deterministic function of publicly available information.
3. In `qdp_hasher.py` line 69, the fallback `hmac_key or SUPER_HASH` means this key is used by default when no override is provided.
4. In `evidence-ledger/src/main.py` line 25, `HMAC_KEY = SUPER_HASH.encode("utf-8")` uses it with no env override mechanism at all.

**Remediation**: Generate a unique, cryptographically random HMAC key per deployment using `secrets.token_hex(64)`. Store it in a secrets manager (HashiCorp Vault, AWS Secrets Manager). Never commit it to source code. The `.env.example` should contain a placeholder only, and startup should fail if the key is not explicitly set.

---

### FINDING C-2: No Authentication on Evidence Ledger, Freedom Engine, OpenClaw Wash, RAG Pipeline, and NVIDIA API Services
- **Severity**: CRITICAL | **CVSS**: 9.8
- **CWE**: CWE-306 (Missing Authentication for Critical Function), CWE-862 (Missing Authorization)
- **MITRE ATT&CK**: T1190 (Exploit Public-Facing Application)
- **OWASP**: A01:2021-Broken Access Control

**Files and Lines**:
- `/home/user/pyraclaw/services/evidence-ledger/src/main.py` lines 108, 151, 175: `/record`, `/verify`, `/entries` -- all unauthenticated
- `/home/user/pyraclaw/services/freedom-engine/src/main.py` line 157: `/process` -- no auth
- `/home/user/pyraclaw/services/openclaw-wash/src/main.py` lines 459-498: `/api/wash`, `/api/rinse`, `/api/seal`, `/api/pipeline` -- no auth
- `/home/user/pyraclaw/services/rag-h100/src/main.py` lines 188, 225, 437-515: `/api/ingest`, `/api/query`, `/api/ingest-repo`, `/api/analyze-corpus` -- no auth
- `/home/user/pyraclaw/services/nvidia-api/src/main.py` lines 128, 165, 216: `/api/chat`, `/api/vision`, `/api/embeddings` -- no auth
- `/home/user/pyraclaw/services/security/src/sovereign_guard.py` lines 564-609: All guard endpoints unauthenticated
- `/home/user/pyraclaw/services/security/src/port_guard.py` lines 209-268: Port knock and block endpoints unauthenticated

Any network-reachable client can:
- Create forged evidence ledger records
- Run the Freedom Engine compliance gate bypass
- Ingest arbitrary data into the RAG pipeline (poisoning the knowledge base)
- Consume NVIDIA API credits via the proxy
- Read the sovereign guard audit log and blocked actions list
- Block arbitrary IPs via port guard without authentication

Only `iaia-cyber` has any auth checks, and even those are weak (see H-1).

**Remediation**: Implement mutual TLS or API key authentication on all inter-service communication. For external-facing endpoints, implement JWT-based authentication with short-lived tokens. Every service should verify identity before processing requests.

---

### FINDING C-3: SSRF via NVIDIA API Vision Endpoint (`image_url` Parameter)
- **Severity**: CRITICAL | **CVSS**: 8.6
- **CWE**: CWE-918 (Server-Side Request Forgery)
- **MITRE ATT&CK**: T1190 (Exploit Public-Facing Application)
- **OWASP**: A10:2021-SSRF

**File**: `/home/user/pyraclaw/services/nvidia-api/src/main.py` lines 166-199

The `/api/vision` endpoint accepts an `image_url` parameter and forwards it directly to the NVIDIA API. The URL is never validated. An attacker could supply internal URLs like `http://redis:6379/`, `http://postgres:5432/`, or cloud metadata endpoints (`http://169.254.169.254/latest/meta-data/`) to probe or exfiltrate data from the internal `pyraclaw-mesh` network (172.44.0.0/16).

**Remediation**: Validate `image_url` against an allowlist of domains or at minimum block RFC 1918 addresses, link-local addresses, and localhost. Example:
```python
from urllib.parse import urlparse
BLOCKED_HOSTS = {"localhost", "127.0.0.1", "169.254.169.254", "metadata.google.internal"}
def validate_url(url: str):
    parsed = urlparse(url)
    if parsed.hostname in BLOCKED_HOSTS or parsed.hostname.startswith("172.") or parsed.hostname.startswith("10."):
        raise HTTPException(status_code=400, detail="Internal URLs not allowed")
```

---

### FINDING C-4: RAG Knowledge Base Poisoning via Unauthenticated Ingest
- **Severity**: CRITICAL | **CVSS**: 8.1
- **CWE**: CWE-94 (Code Injection), CWE-1284 (Improper Validation of Specified Quantity in Input)
- **MITRE ATT&CK**: T1565.001 (Data Manipulation: Stored Data)
- **OWASP**: A03:2021-Injection

**File**: `/home/user/pyraclaw/services/rag-h100/src/main.py` lines 188-222, 437-501

The `/api/ingest` and `/api/ingest-repo` endpoints accept arbitrary text with no authentication, no input sanitization, and no size limits (beyond what FastAPI/Pydantic impose). An attacker can:
1. Inject poisoned documents that will be retrieved and used as context for Claude/NIM generation
2. Submit adversarial prompts disguised as documents that manipulate LLM output
3. Flood the in-memory `chunks_store` list to cause OOM (no upper bound on number of documents/chunks)

Additionally, `/api/ingest-repo` at line 419 takes a `repo_root` path parameter, which could allow path traversal to read arbitrary filesystem directories inside the container.

**Remediation**: Add authentication, validate and sanitize input text, impose size and rate limits, and restrict `repo_root` to an allowlist of paths.

---

## HIGH FINDINGS

### FINDING H-1: Weak Authentication Scheme on iAiA Cyber Specialist
- **Severity**: HIGH | **CVSS**: 7.5
- **CWE**: CWE-287 (Improper Authentication), CWE-307 (Improper Restriction of Excessive Authentication Attempts)
- **MITRE ATT&CK**: T1078 (Valid Accounts)
- **OWASP**: A07:2021-Identification and Authentication Failures

**File**: `/home/user/pyraclaw/services/iaia-cyber/src/main.py` lines 147-163

The `check_auth` function:
1. White hat mode (line 149): **No authentication at all** -- anyone can use defensive security tools.
2. Grey hat mode (line 153): If `IAIA_AUTH_TOKEN` env is empty string (the default on line 52), the condition `IAIA_AUTH_TOKEN and auth_token != IAIA_AUTH_TOKEN` evaluates to `False`, meaning **any non-empty token passes**. This is because `""` is falsy in Python.
3. Black hat mode (line 158): Same token bypass vulnerability. The sovereign ORCID check (line 159) uses a simple string comparison against a publicly known ORCID.
4. No rate limiting on auth attempts.

**Remediation**: Require `IAIA_AUTH_TOKEN` to be set (fail startup if empty). Use constant-time comparison (`hmac.compare_digest`). Add rate limiting.

---

### FINDING H-2: Truncated Hash Values Weaken QDP Integrity Claims
- **Severity**: HIGH | **CVSS**: 6.5
- **CWE**: CWE-328 (Use of Weak Hash), CWE-327 (Use of a Broken or Risky Cryptographic Algorithm)
- **OWASP**: A02:2021-Cryptographic Failures

**Files**:
- `/home/user/pyraclaw/services/iaia-cyber/src/main.py` lines 69-70: `sha512` and `sha3_512` truncated to `[:32]` (32 hex chars = 128 bits)
- `/home/user/pyraclaw/services/rag-h100/src/main.py` lines 72-73: Same truncation
- `/home/user/pyraclaw/services/openclaw-wash/src/main.py` lines 120-121: Same truncation

The QDP "4-layer" seal is marketed as using SHA-512 and SHA3-512, but two of the four layers are truncated to 128 bits. This reduces collision resistance and makes the "quad-dimensional" claim misleading. Meanwhile, `sovereign_guard.py` (line 269-273) uses full hashes, and `qdp_hasher.py` uses BLAKE2b+HMAC instead of SHA3. The inconsistency across services means there is no single QDP standard -- there are at least 3 different implementations.

**Remediation**: Standardize on a single QDP implementation (the one in `qdp_hasher.py` or `sovereign_guard.py`). Do not truncate cryptographic hashes. Import from a shared library rather than reimplementing in every service.

---

### FINDING H-3: In-Memory State With No Persistence or Backup
- **Severity**: HIGH | **CVSS**: 7.1
- **CWE**: CWE-404 (Improper Resource Shutdown or Release)
- **OWASP**: A09:2021-Security Logging and Monitoring Failures

**Files**:
- `/home/user/pyraclaw/services/evidence-ledger/src/main.py` line 30: `ledger: List[Dict] = []`
- `/home/user/pyraclaw/services/security/src/sovereign_guard.py` line 233: `self._audit_log: List[Dict] = []`
- `/home/user/pyraclaw/services/security/src/port_guard.py` lines 43-45: `knock_log`, `blocked_ips`, `wiseer_scars`
- `/home/user/pyraclaw/services/iaia-cyber/src/main.py` lines 59-60: `audit_log`, `analysis_cache`
- `/home/user/pyraclaw/services/openclaw-wash/src/main.py` line 111: `ledger: List[Dict] = []`
- `/home/user/pyraclaw/services/rag-h100/src/main.py` lines 65-66: `documents`, `chunks_store`

All critical security state -- audit logs, evidence ledger records, blocked IPs, RAG documents -- is stored in Python lists/dicts in memory. A container restart loses all evidence, all audit trails, all blocked IPs, and all ingested documents. This directly contradicts SOC 2 CC7/CC8 (System Operations / Change Management) and GDPR Article 30 (Records of Processing).

**Remediation**: Persist to PostgreSQL (already in the docker-compose) or Redis. The evidence ledger in particular must use durable storage.

---

### FINDING H-4: All Service Ports Exposed to Host Network
- **Severity**: HIGH | **CVSS**: 6.8
- **CWE**: CWE-668 (Exposure of Resource to Wrong Sphere)
- **MITRE ATT&CK**: T1046 (Network Service Discovery)
- **OWASP**: A05:2021-Security Misconfiguration

**File**: `/home/user/pyraclaw/docker-compose.pyraclaw-gpu.yml`

Every service binds its port to `0.0.0.0` on the host:
- Lines 53, 83, 113: NemoClaw GPU (19000-19002)
- Lines 175, 196, 213, etc.: All core services (8001-8014)
- Lines 609, 629, 647: Data stores (5432 PostgreSQL, 6333-6334 Qdrant, 6379 Redis)
- Lines 670, 690: Monitoring (9090 Prometheus, 3001 Grafana)

PostgreSQL, Redis, and Qdrant are directly reachable from outside the host. Combined with FINDING C-2 (no auth on most services), this means the entire stack is effectively open.

**Remediation**: For internal-only services, remove port mappings or bind to `127.0.0.1`. Only expose the frontend (3000) and any necessary API gateway. Use Docker network `pyraclaw-mesh` for inter-service communication without host binding. Example: `"127.0.0.1:5432:5432"` or remove the `ports:` section entirely for internal services.

---

### FINDING H-5: Grafana Default Admin Password
- **Severity**: HIGH | **CVSS**: 7.2
- **CWE**: CWE-1393 (Use of Default Credentials)
- **MITRE ATT&CK**: T1078.001 (Default Accounts)
- **OWASP**: A07:2021-Identification and Authentication Failures

**File**: `/home/user/pyraclaw/docker-compose.pyraclaw-gpu.yml` line 692
```
GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD:-admin}
```

The default Grafana password is `admin`. Combined with port exposure (3001 bound to host), this provides unauthenticated dashboard access to the monitoring stack.

**Remediation**: Remove the default value. Require `GRAFANA_PASSWORD` to be set explicitly, similar to `POSTGRES_PASSWORD` which correctly uses `${POSTGRES_PASSWORD:?POSTGRES_PASSWORD required}`.

---

### FINDING H-6: Redis Exposed Without Authentication
- **Severity**: HIGH | **CVSS**: 7.5
- **CWE**: CWE-306 (Missing Authentication for Critical Function)
- **MITRE ATT&CK**: T1190 (Exploit Public-Facing Application)

**File**: `/home/user/pyraclaw/docker-compose.pyraclaw-gpu.yml` lines 643-659

Redis is exposed on port 6379 with no `requirepass` configuration. The command on line 648 only sets memory limits and AOF, not authentication. Any network-reachable client can read/write all cached data.

**Remediation**: Add `--requirepass ${REDIS_PASSWORD:?REDIS_PASSWORD required}` to the Redis command and update all service connection strings.

---

### FINDING H-7: Cloudflare Audience Tokens and Session Hashes in Deployment Evidence
- **Severity**: HIGH | **CVSS**: 6.0
- **CWE**: CWE-200 (Exposure of Sensitive Information), CWE-532 (Information Exposure Through Log Files)
- **MITRE ATT&CK**: T1552.001 (Credentials in Files)

**Files**:
- `/home/user/pyraclaw/services/iaia-cyber/deployments/2026-04-07_openclaw-nemoclaw-capture.json` lines 11-13
- `/home/user/pyraclaw/services/iaia-cyber/deployments/2026-04-07_instance-chain.json` lines 12-15
- `/home/user/pyraclaw/services/iaia-cyber/deployments/2026-04-07_constellation-capture.json` lines 11-14, 23-24, 35-36

These JSON files contain Cloudflare Access audience IDs and session hashes (e.g., `"cloudflare_audience": "2d0d6af4ea76eb..."`, `"session_hash": "7473b97a79d9..."`) committed to the repository. While audience IDs are semi-public, session hashes could aid session replay attacks if the sessions are still valid or if the session generation is predictable.

**Remediation**: Redact session hashes from committed evidence files. Keep full evidence in a separate, access-controlled evidence vault.

---

### FINDING H-8: Brev.dev Organization IDs and Internal Infrastructure Details Committed
- **Severity**: HIGH | **CVSS**: 5.3
- **CWE**: CWE-200 (Information Exposure)
- **MITRE ATT&CK**: T1592 (Gather Victim Host Information)

**Files**:
- `/home/user/pyraclaw/services/iaia-cyber/src/pyrahal.py` lines 37-109: Full internal hostnames, Brev environment IDs, org IDs, Jupyter URLs, code-server URLs
- `/home/user/pyraclaw/services/iaia-cyber/deployments/*.json`: All five files contain internal infrastructure details
- `/home/user/pyraclaw/.env.example` line 16: `GOOGLE_PROJECT_NUMBER=725993730956` (actual GCP project number, not a placeholder)

Detailed fabric topology including instance IDs (`org-37L5GKY1mkuxGDVvutsugq3Kix1`), Jupyter lab URLs, code-server hostnames, GPU inventory, and IP addresses provides an attacker with a complete network map for targeted attacks.

**Remediation**: Move infrastructure topology to runtime configuration. Remove actual project numbers, org IDs, and internal hostnames from committed code. Use environment variables with placeholders in `.env.example`.

---

## MEDIUM FINDINGS

### FINDING M-1: Inconsistent QDP Implementation Across Services (3+ Variants)
- **Severity**: MEDIUM | **CVSS**: 5.0
- **CWE**: CWE-327 (Use of a Broken or Risky Cryptographic Algorithm)

There are at least 3 distinct QDP implementations:
1. `sovereign_guard.py`: SHA-256 + SHA-512 + SHA3-256 + SHA3-512 (full hashes)
2. `qdp_hasher.py`: SHA-256 + SHA-512 + BLAKE2b + HMAC-SHA-256 (different algorithms)
3. `main.py` (iaia-cyber, rag-h100, openclaw-wash, nvidia-api): SHA-256 + SHA-512[:32] + SHA3-256 + SHA3-512[:32] (truncated)

The "5-dip seal" in `port_guard.py` and `openclaw-wash` is yet another variant. Verification across services will fail because the hash algorithms and output lengths differ.

**Remediation**: Create a single `pyraclaw-crypto` shared library with one canonical QDP implementation.

---

### FINDING M-2: No Input Size Validation on Multiple Endpoints
- **Severity**: MEDIUM | **CVSS**: 5.3
- **CWE**: CWE-400 (Uncontrolled Resource Consumption)
- **OWASP**: A05:2021-Security Misconfiguration

**Files**:
- `/home/user/pyraclaw/services/iaia-cyber/src/main.py` line 217: `AnalyzeRequest.code` has no max length
- `/home/user/pyraclaw/services/rag-h100/src/main.py` line 137: `IngestRequest.text` has no max length
- `/home/user/pyraclaw/services/openclaw-wash/src/main.py` line 421: `WashRequest.data` has no max length
- `/home/user/pyraclaw/services/iaia-cyber/src/main.py` line 239: `ForensicsRequest.data` has no max length (though truncated at 5000 chars in usage at line 443)

**Remediation**: Add `max_length` constraints to all string fields in Pydantic models. Example: `code: str = Field(..., max_length=100000)`.

---

### FINDING M-3: No Rate Limiting on API Endpoints
- **Severity**: MEDIUM | **CVSS**: 5.3
- **CWE**: CWE-770 (Allocation of Resources Without Limits)
- **OWASP**: A05:2021-Security Misconfiguration

Only `port_guard.py` (lines 218-221) implements rate limiting. No other service has rate limiting. The iaia-cyber `/api/analyze` endpoint triggers expensive Claude API calls with no throttling.

**Remediation**: Add `slowapi` or similar rate limiting middleware to all FastAPI applications.

---

### FINDING M-4: No CORS Configuration on Most Services
- **Severity**: MEDIUM | **CVSS**: 4.3
- **CWE**: CWE-942 (Permissive Cross-Domain Policy)
- **OWASP**: A05:2021-Security Misconfiguration

Only `port_guard.py` imports `CORSMiddleware` (line 29) but never actually adds it to the app. No other service configures CORS. If the frontend (`prototype-casa` on port 3000) makes cross-origin API calls, browsers will block them -- or if CORS is configured permissively elsewhere, it could allow cross-site attacks.

**Remediation**: Add explicit CORS configuration to all services, restricting origins to known frontends.

---

### FINDING M-5: No TLS/HTTPS Enforcement
- **Severity**: MEDIUM | **CVSS**: 5.9
- **CWE**: CWE-319 (Cleartext Transmission of Sensitive Information)
- **OWASP**: A02:2021-Cryptographic Failures

All inter-service communication uses `http://`. No TLS termination is configured. The Docker Compose file has no TLS proxy (Traefik, Nginx with certs, etc.). API keys (ANTHROPIC_API_KEY, NVIDIA_API_KEY) are transmitted in plaintext within the Docker network.

**Remediation**: Add a reverse proxy with TLS termination. For internal service mesh, consider mTLS via a service mesh (Istio, Linkerd) or at minimum TLS between containers.

---

### FINDING M-6: Sovereign Guard Audit Log Accessible Without Authentication
- **Severity**: MEDIUM | **CVSS**: 5.3
- **CWE**: CWE-200 (Information Exposure)

**File**: `/home/user/pyraclaw/services/security/src/sovereign_guard.py` lines 600-609

The `/api/guard/audit-log` and `/api/guard/blocked-actions` endpoints expose security-sensitive data (who attempted what protected actions, which agents were blocked) with no authentication. Line 603 directly accesses `guard._audit_log` (private attribute via public endpoint).

---

### FINDING M-7: Unbounded In-Memory Growth (DoS Vector)
- **Severity**: MEDIUM | **CVSS**: 5.3
- **CWE**: CWE-400 (Uncontrolled Resource Consumption)

**Files**:
- `/home/user/pyraclaw/services/security/src/port_guard.py` lines 43-45: `knock_log`, `blocked_ips`, `wiseer_scars` grow without bound
- `/home/user/pyraclaw/services/rag-h100/src/main.py` line 66: `chunks_store` grows without bound
- `/home/user/pyraclaw/services/evidence-ledger/src/main.py` line 30: `ledger` grows without bound
- `/home/user/pyraclaw/services/iaia-cyber/src/main.py` line 141-142: `audit_log` has a 10000-entry cap (good) but `analysis_cache` has none

**Remediation**: Implement bounded collections with eviction policies (LRU cache or periodic cleanup).

---

### FINDING M-8: Google Cloud Project Number Hardcoded in .env.example
- **Severity**: MEDIUM | **CVSS**: 4.0
- **CWE**: CWE-200 (Information Exposure)

**File**: `/home/user/pyraclaw/.env.example` line 16: `GOOGLE_PROJECT_NUMBER=725993730956`

This is an actual GCP project number, not a placeholder like the API keys. It enables targeted attacks against the GCP project.

---

### FINDING M-9: Path Traversal in RAG Repo Ingest
- **Severity**: MEDIUM | **CVSS**: 5.5
- **CWE**: CWE-22 (Path Traversal)

**File**: `/home/user/pyraclaw/services/rag-h100/src/main.py` lines 428-429

The `IngestRepoRequest` accepts a `repo_root` parameter defaulting to `/repo`. An attacker could supply paths like `/etc` or `/proc` to read sensitive system files. While the container volume mount (docker-compose line 533) maps `.:/repo:ro`, the parameter itself is not validated.

---

### FINDING M-10: NVIDIA API Key Verification Endpoint Could Be Abused
- **Severity**: MEDIUM | **CVSS**: 4.3
- **CWE**: CWE-200 (Information Exposure)

**File**: `/home/user/pyraclaw/services/nvidia-api/src/main.py` lines 246-269

The `/api/verify-key` endpoint accepts arbitrary NVIDIA API keys and tests them. This could be used as a key validation oracle by an attacker who has obtained leaked keys.

---

### FINDING M-11: Non-Constant-Time ORCID Comparison for Authorization
- **Severity**: MEDIUM | **CVSS**: 4.7
- **CWE**: CWE-208 (Observable Timing Discrepancy)

**File**: `/home/user/pyraclaw/services/security/src/sovereign_guard.py` line 244: `authorised = orcid == self._authorised_orcid`
**File**: `/home/user/pyraclaw/services/iaia-cyber/src/main.py` line 159: `sovereign_override != SOVEREIGN_ORCID`

Standard Python string comparison (`==` / `!=`) is vulnerable to timing attacks. While ORCIDs are public identifiers, this pattern in authorization checks should use `hmac.compare_digest()`.

---

## LOW / INFORMATIONAL FINDINGS

### FINDING L-1: Compliance Audit Always Returns "COMPLIANT"
- **Severity**: LOW | **CVSS**: 2.0

**File**: `/home/user/pyraclaw/services/security/src/sovereign_guard.py` lines 402-457

The `run_compliance_audit()` method always returns `"status": "COMPLIANT"` for every framework. It performs no actual checks. Similarly, the SOC 2 report (lines 461-484) always says `"READY FOR AUDIT"`. This creates a false sense of compliance.

---

### FINDING L-2: Freedom Engine Axiom Checks Are Largely Hardcoded to Pass
- **Severity**: LOW | **CVSS**: 2.0

**File**: `/home/user/pyraclaw/services/freedom-engine/src/main.py` lines 93-140

Axioms 1, 2, 4, 5, and 7 always return `passed: True` with static reasons. Only axioms 3 (consent) and 6 (accountability) perform actual validation. The compliance gate is therefore almost always "ALLOW".

---

### FINDING L-3: Port Guard Block Endpoint Has No Access Control
- **Severity**: LOW | **CVSS**: 3.5

**File**: `/home/user/pyraclaw/services/security/src/port_guard.py` lines 257-268

The `/api/port/block` endpoint allows anyone to block any IP address. An attacker could use this to deny service to legitimate clients.

---

### FINDING L-4: Docker Compose Uses `version: "3.9"` (Deprecated)
- **Severity**: INFO
- **File**: `/home/user/pyraclaw/docker-compose.pyraclaw-gpu.yml` line 6

The `version` key is deprecated in modern Docker Compose and can be removed.

---

### FINDING L-5: QDP Hash Inconsistency in Deployment Evidence Files
- **Severity**: INFO

The deployment evidence files use SHA-512 truncated to 32 chars in some files (e.g., `zamp5nn35-onboard.json` lines 40-41: `sha512` and `sha3_512` are 32 chars) while `constellation-capture.json` (lines 72-73) uses full 64-char hashes. This inconsistency means evidence integrity cannot be uniformly verified.

---

### FINDING L-6: `uuid.uuid4()[:8]` or `[:12]` Truncation Increases Collision Risk
- **Severity**: INFO
- **CWE**: CWE-330 (Use of Insufficiently Random Values)

Used across all services for IDs. 8 hex chars = 32 bits of entropy gives ~50% collision probability at ~65,000 records (birthday paradox). For a production evidence ledger, this is concerning.

**Remediation**: Use full UUIDs or at minimum 16+ characters.

---

## SUPPLY CHAIN OBSERVATIONS

- **Base images**: `nginx:1.25-alpine`, `pgvector/pgvector:pg16`, `qdrant/qdrant:v1.9.0`, `redis:7.2-alpine`, `prom/prometheus:v2.50.0`, `grafana/grafana:10.3.1` -- all pinned to specific versions (good). However, no SHA256 digest pinning for maximum reproducibility.
- **Python dependencies**: No `requirements.txt` or `pyproject.toml` visible in the audited files; dependency management could not be fully assessed.
- **Container runtime**: NemoClaw uses `runtime: nvidia` which requires the NVIDIA Container Toolkit and trusts the GPU driver stack.

---

## SUMMARY RISK MATRIX

| ID | Severity | CVSS | Category | Primary CWE |
|----|----------|------|----------|-------------|
| C-1 | CRITICAL | 9.1 | Hardcoded HMAC key | CWE-798 |
| C-2 | CRITICAL | 9.8 | Missing auth (6 services) | CWE-306 |
| C-3 | CRITICAL | 8.6 | SSRF in vision endpoint | CWE-918 |
| C-4 | CRITICAL | 8.1 | RAG knowledge poisoning | CWE-94 |
| H-1 | HIGH | 7.5 | Weak auth bypass (iaia-cyber) | CWE-287 |
| H-2 | HIGH | 6.5 | Truncated QDP hashes | CWE-328 |
| H-3 | HIGH | 7.1 | In-memory-only state | CWE-404 |
| H-4 | HIGH | 6.8 | All ports host-exposed | CWE-668 |
| H-5 | HIGH | 7.2 | Grafana default password | CWE-1393 |
| H-6 | HIGH | 7.5 | Redis no auth | CWE-306 |
| H-7 | HIGH | 6.0 | Session hashes in repo | CWE-200 |
| H-8 | HIGH | 5.3 | Infra details committed | CWE-200 |

**Top 3 Immediate Actions**:
1. Rotate and externalize the HMAC key (`SUPER_HASH`) -- it is compromised by being in source code.
2. Add authentication to all services, especially evidence-ledger, RAG pipeline, and the NVIDIA API proxy.
3. Stop exposing PostgreSQL (5432), Redis (6379), and Qdrant (6333) ports to the host network.

---

## QDP FORENSIC SEAL

```
SHA-256:  afd3ea68f7e258b6de14234cc12bca226e02b2fe05339fd5045e9303811f659b
SHA-512:  18dbbdb4d39d9b05b8d1b0c3aa70ff79
SHA3-256: 84e2711b3849d7b5165e9222081a02dbdf9249a1019d5432f5beb5365a4e7406
SHA3-512: 7f4d7ac7dda3a067a2ed8d17da14064e
```

**Sealed by:** iAiA 2 Cyber Specialist v2.0.0
**Sealed at:** 2026-04-07T08:25:43Z
**Patent:** PCT/EP2025/080977 | US 19/541,276
**DOI:** 10.5281/zenodo.18910246

*This report was generated by an AI security analyst (EU AI Act Article 13).
All findings are evidence-backed with file paths and line numbers.
No overclaiming. Results-driven only.*
