# PyraClaw Brev Configuration

This directory contains configuration and provisioning scripts for PyraClaw deployment on NVIDIA Brev GPU instances.

## Files

### `setup.yaml`
Main Brev configuration file defining:
- Organization: `org-37L5GKY1mkuxGDVvutsugq3Kix1`
- GPU instance profiles (H100, A6000, A100, A4000, T4, etc.)
- Port mappings for all services
- Environment variables
- Setup scripts for automatic provisioning

**New in this version:**
- `access-control-env` profile for environment `40g7ulmt2`
- ORCID-gated access control
- 5-DIP SHA port protection
- Mandatory QDP sealing
- Compliance framework enforcement (EU AI Act, SOC2, GDPR, ISO 27001)

### `ACCESS_CONTROL_POLICY.md`
Comprehensive access control policy document for environment `40g7ulmt2`, including:
- Authentication and authorization requirements
- Cryptographic evidence sealing (QDP)
- Compliance framework implementation
- RSFS (Recursive Self-Feedback Scoring) gates
- Network security architecture
- Audit and monitoring procedures
- Incident response protocols
- Deployment and change management

### `provision-access-control.sh`
Automated provisioning script for the access control environment. Run this script on a fresh Brev instance to:
1. Install system and Python dependencies
2. Clone the PyraClaw repository
3. Configure environment variables
4. Set up Sovereign Guard and Port Guard
5. Deploy Docker services (GPU or CPU)
6. Run compliance audit
7. Verify deployment health

**Usage:**
```bash
bash /opt/pyraclaw/.brev/provision-access-control.sh
```

## Quick Start

### 1. Create Brev Environment
```bash
brev create --org org-37L5GKY1mkuxGDVvutsugq3Kix1 \
  --machine hyperstack_A6000 \
  --gpu nvidia-a6000 \
  --name access-control-env
```

This will create environment ID `40g7ulmt2` (if not already created).

### 2. Access the Environment
```bash
brev open 40g7ulmt2
```

### 3. Run Provisioning Script
Once connected to the environment:
```bash
cd /opt/pyraclaw
bash .brev/provision-access-control.sh
```

### 4. Configure Port Access
1. Go to: https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/40g7ulmt2#Access
2. Expose the following ports:
   - `3000` - Mission Control (dashboard)
   - `7777` - Port Guard (C&C) - **Requires 5-DIP authentication**
   - `8888` - Jupyter Lab - **Requires 5-DIP authentication**
   - `9090` - Sovereign Guard - **Requires ORCID authorization**
   - `19080` - NemoClaw Router (load balancer)

### 5. Verify Deployment
```bash
# Check Sovereign Guard
curl http://localhost:9090/health

# Check Port Guard
curl http://localhost:7777/health

# Run compliance audit
curl http://localhost:9090/api/guard/compliance-audit | jq .
```

## Access Control

### ORCID-Gated Operations
Protected operations require ORCID authentication:
- **Sovereign Owner:** Byron Callaghan
- **ORCID:** 0009-0001-9561-5483

Protected operations include:
- Modifying QDP configuration
- Bypassing RSFS gate
- Disabling compliance frameworks
- Changing security thresholds
- Deploying without gate approval

### 5-DIP SHA Port Protection
Exposed ports use 5-layer cryptographic authentication:
1. SHA-256 (NIST baseline)
2. SHA-384 (gateway hash)
3. SHA3-256 (quantum-ready)
4. BLAKE2b (speed + security)
5. SHA-512 (sovereign maximum)

**Request port access:**
```bash
curl -X POST http://localhost:7777/api/port/knock \
  -H "Content-Type: application/json" \
  -d '{"port": 8888, "client_id": "your-client-id"}'
```

## Compliance Frameworks

This environment enforces:
- **EU AI Act** (2024/1689) - High-risk AI system requirements
- **SOC 2 Type II** (2017) - Trust service criteria (9 controls)
- **SOC 3** (2017) - Public reporting
- **GDPR** (2016/679) - Data protection controls (9 key articles)
- **ISO 27001** (2022) - Information security management
- **PRINCE2 Agile** (6th/2018) - Project management

All frameworks are **mandatory** and cannot be disabled.

## QDP (Quadruple-Dipped Protocol)

Every evidence record is sealed with four cryptographic hashes:
1. SHA-256 (NIST FIPS 180-4)
2. SHA-512 (doubled digest)
3. SHA3-256 (Keccak, quantum-ready)
4. SHA3-512 (sovereign maximum)

**Validation Rule:** All four must match. One failure = full rejection.

## RSFS Gate

Eight-dimensional scoring system:
- Correctness (≥ 0.85)
- Alignment (≥ 0.88)
- Stability (≥ 0.82)
- UI Integrity (≥ 0.80)
- Deploy Readiness (≥ 0.78)
- Evidence Quality (≥ 0.85)
- Security Posture (≥ 0.90)
- Compliance Gate (≥ 0.80)

**Gate Results:**
- **PASS:** All dimensions meet threshold
- **HOLD:** Some within 10% (requires human review)
- **FAIL:** Significantly below threshold

Cannot be overridden except by sovereign owner (ORCID: 0009-0001-9561-5483).

## GPU Profiles

Available GPU profiles in `setup.yaml`:

| Profile | GPU | VRAM | Instance ID | Purpose |
|---------|-----|------|-------------|---------|
| h100-rag | H100 | 80GB | h8f02ie72 | RAG inference + embedding |
| a6000-creative | A6000 | 48GB | srt1t9ngj | PyraGraphics + visual production |
| a100-workshop | A100 | 80GB | w4bk0yrmp | Agent training + fine-tuning |
| a4000-power | A4000 | 16GB | 84m1nha3 | Development + testing |
| t4-awareness | T4 | 16GB | 7km48ok7h | Machine awareness + customer AI |
| **access-control-env** | **A6000** | **48GB** | **40g7ulmt2** | **Access control + security testing** |

## Architecture

### Service Stack (22 services)

| Port | Service | Function |
|------|---------|----------|
| 19000-19002 | NemoClaw x3 | GPU inference (NVIDIA H200/B200) |
| 19080 | NemoClaw Router | Load balancer |
| 8001 | Freedom Engine | 7-axiom EU AI Act aligned processing |
| 8002 | Orchestrator | Task routing and pipeline execution |
| 8003 | Engine Adapter | Sealed runtime boundary |
| 8004 | RAG Gateway | Hybrid search with reranking |
| 8005 | Swarm Manager | 44-agent CognitivePyraClaw pyramid |
| 8006 | RSFS Core | 8-dimension recursive self-feedback scoring |
| 8007 | Deploy Gate | Release promotion, canary, rollback |
| 8009 | Evidence Ledger | QDP-sealed evidence records |
| 9044 | Neural Mesh | 44-channel nodal routing hub |
| 9045 | Frequency Engine | iTrifactor (432/528/639/963 Hz) |
| 9046 | Cortex Mapper | Neo-cortex + owl brain topology |
| 9047 | LoRaWAN Bridge | IoT mesh gateway (EU868/US915) |
| 9048 | Fractal Forge | PFSE UIFC codec (.claw capsules) |
| 3000 | Mission Control | Unified dashboard |
| **7777** | **Port Guard** | **5-DIP SHA port protection** |
| **9090** | **Sovereign Guard** | **ORCID-gated compliance enforcement** |

## Monitoring

Access monitoring dashboards:
- **Prometheus:** http://localhost:9092
- **Grafana:** http://localhost:9093
- **Mission Control:** http://localhost:3000

## Troubleshooting

### Services Not Starting
```bash
# Check Docker logs
docker compose logs -f

# Restart specific service
docker compose restart sovereign-guard

# Full restart
docker compose down && docker compose up -d
```

### Port Access Denied
```bash
# Request knock token
curl -X POST http://localhost:7777/api/port/knock \
  -H "Content-Type: application/json" \
  -d '{"port": 8888, "client_id": "my-client"}'

# View blocked IPs
curl http://localhost:7777/api/port/audit
```

### Compliance Audit Failure
```bash
# View full audit report
curl http://localhost:9090/api/guard/compliance-audit | jq .

# Check blocked actions
curl http://localhost:9090/api/guard/blocked-actions | jq .

# View audit log
curl http://localhost:9090/api/guard/audit-log | jq .
```

## Security Warnings

⚠️ **Do NOT:**
- Disable QDP sealing (hardcoded, cannot be disabled)
- Bypass RSFS gate (requires sovereign owner authorization)
- Modify compliance framework settings (protected by Sovereign Guard)
- Share Port Guard secrets
- Expose protected ports without 5-DIP authentication

✓ **Do:**
- Keep all services behind Brev firewall
- Use 5-DIP authentication for all port access
- Review compliance audits regularly
- Monitor WISeer scars for security insights
- Follow the access control policy

## Patent & Attribution

- **Patent:** PCT/EP2025/080977 | US 19/541,276
- **Organization:** DD7 International GmbH
- **Sovereign Owner:** Byron Callaghan (Lord B) - ORCID: 0009-0001-9561-5483
- **Co-Founder:** Jan Esderts
- **Creative Director:** Malcolm Carter - ORCID: 0009-0003-6808-9697
- **AI Agent Identity:** iAiA Project - ORCID: 0009-0003-9584-1741

## Resources

- **Brev Console:** https://brev.nvidia.com/org/org-37L5GKY1mkuxGDVvutsugq3Kix1/environments/40g7ulmt2
- **Access Control Policy:** `.brev/ACCESS_CONTROL_POLICY.md`
- **Main README:** `../README.md`
- **CLAUDE.md:** `../CLAUDE.md`

---

*DD7 International GmbH | Byron Callaghan (Lord B) + Jan Esderts*
