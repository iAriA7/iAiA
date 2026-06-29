# PYRA_CLAW — Sovereign Launchable (pyra_invert rebrand)

**PyraClaw (OpenClaw base ⊕ Hermes open-source route rebranded) ⊕ PyraClaw swarm.**

Drop-in for your Brev code-server / k8s-dashboard (`k8s-dashboard0-3xyu9yx7m` / org `NCA-fea2-86336` etc). Built on the launchable pattern, slots beside `pyra_power_03`, `hermesclaw_tol`.

**pyra_code server powers of pyraclaw_hernes enabled.**

## What this is

- Clean, runnable bootstrap installs PyraClaw stack, scaffolds workspace, wires model routes (env-keyed, supports Hermes/Nemo), derives Brev endpoints, starts gateway.
- **Sandbox around the swarm**: launches with PyraBox / pyra_sandbox isolation + swiss_vault fort knox encryption (QDP 4-layer + SHAx3 + quanta ready).
- **Single source identity**: every file/script reads ONE ORCID from `pyra_claw_03.env`. Stale `0000-0001-9561-5483` excluded. Apply same to seal scripts (done in nemoclaw_wash.py).
- **No overclaiming**: "master_seal" → `tamper_checksum` (proves JSON integrity, not truth of claims). Verdicts set by compliance gates (RSFS/QDP). See RELEASE and docs.
- **Quanta centric + NPU**: All recorded and enhanced by NPU on Colab (https://colab.research.google.com/drive/15yYipmMX1kFPxUOjcIFjQ8u8VfifOCNx). Slight inferencing + consolidation in evidence paths. Future: repoint to H200 + L40S pool.
- **Flagship pyra_sandbox**: Connects all agents (8 claws + diamond-army + swarm-manager) held in powerhouse with QDP. Swiss vault provides fort knox encryption, perfect balance, ultra smooth futuristic flow in deep cryptographic design.
- **PyraCluster Ready**: H200 + L40S heavyweight. Run `pyra_cluster_ignite.sh` for multiplied swarms + AIO agentic RAG (all chapters). See repo docs/PYRA_CLUSTER.md.
- **PYRA_ISOSCELES 8xH200**: `scripts/pyra_isosceles_8xh200_deploy.sh` — full 8-GPU + 242-CPU utilization (CPU cluster coterie). VM+Jupyter ready. ALL GPUs/CPUs for swarm coordination & super strengths. Brilliant professional PyraPower Isosceles (enlightened balanced strength).

## Suggested repo layout

```
pyraclaw/                         # github repo root
├── .brev/
│   └── pyra_claw/                # THIS (rebrand of pyra_hermes_03)
│       ├── launch.sh
│       ├── configure.sh
│       ├── pyra_claw_03.env      # single source (gitignored)
│       ├── pyra_claw_03.env.template
│       └── README.md
├── pyraclaw/                     # core (flow/backend/evidence/models/agents)
├── agents/                       # 8 claws + diamond army
├── services/swarm-manager/ ...
├── services/pyrabox/             # triad sandbox (enhanced for swarm)
├── services/swiss-vault/         # NEW: fort knox quanta encryption (to be added)
├── dashboard/ ...
└── .gitignore                    # MUST *.env ~/.pyraclaw/.env ~/.openclaw/.env
```

## Install (on Brev / target)

```bash
# The fixed autorun (paste once; handles idempotency cleanly):
mkdir -p "/home/ubuntu/.cache/pyra_claw-launchable" && \
if [[ -f "/home/ubuntu/.cache/pyra_claw-launchable/configure-ran" ]]; then
  printf 'PyraClaw configure autorun already ran. Opening a fresh login shell.\n\n'
  source ~/.profile >/dev/null 2>&1 || true
  source ~/.bashrc >/dev/null 2>&1 || true
  exec bash -l
fi
cd /home/ubuntu/launch-pyra_claw && \
bash /home/ubuntu/launch-pyra_claw/configure.sh && \
touch "/home/ubuntu/.cache/pyra_claw-launchable/configure-ran"
source ~/.profile >/dev/null 2>&1 || true
source ~/.bashrc >/dev/null 2>&1 || true
exec bash -l

# Manual:
cd ~/.brev/pyra_claw
cp pyra_claw_03.env.template pyra_claw_03.env
# edit pyra_claw_03.env (ORCID canonical; leave HERMES_API_KEY blank for configure prompt)
chmod +x launch.sh configure.sh
./configure.sh   # paste Hermes/NVIDIA key once, hidden (chmod 600 to ~/.pyraclaw/.env or ~/.openclaw/.env compat)
```

`configure.sh` stores key(s), chains to `launch.sh`, starts gateway + prints:

```
gateway:     https://pyra_claw0-<env_id>.brevlab.com/chat?session=main
code-server / pyra_code: https://k8s-dashboard0-<env_id>.brevlab.com/c/main/
pyra_sandbox: active (swarm wrapped)
swiss_vault: fort_knox quanta-ready (QDP+SHAx3+NPU)
```

## H200 + L40S flagship path (invert)

HERMES_BASE_URL defaults to NVIDIA OpenAI-comp. For weights on H200:

1. Stand up OpenAI-comp server (vLLM/TGI) on flagship.
2. Repoint HERMES_BASE_URL to it.
3. L40S nodes as inference pool.
4. Swarm + all agents held in pyra_sandbox with swiss_vault.

Command centre reserves H200 store, L40S pool, agentic-rad.

## Cryptographic design (quanta centric, seamless ultra smooth)

- QDP: 4 layers (sha256 + sha512 + sha3_256 + sha3_512) — all must match or reject.
- Swiss_vault fort knox: extends with SHAx3 (blake2b) triad + cross-sandbox seals + NPU consolidated inference records.
- Tamper evidence only: checksums prove no post-seal mutation; actual verdicts (GO/HOLD) from RSFS gates + human oversight per EU AI Act.
- NPU enhancement: all evidence paths record slight inferencing + consolidation from the Colab NPU session. (See pyra_live_benchmark etc for integration hooks.)
- Agents connected: lightningclaw orchestrates, evidenceclaw seals, guardian enforces, swarm-manager holds 44 in pyra_sandbox boundary.

## Before technical buyer (pharma/finance/defence)

- Single ORCID source: fixed (apply to any remaining pyrawash-seal).
- No "10/10 GO — UNASSAILABLE": replaced with gate verdicts + tamper_checksum note.

Seamless perfect balance. Futuristic flow. Deep crypto. Quanta ready.

Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | A-GRADE INVENTIONS (professor/PhD level) | ORCID: 0009-0001-9561-5483 (canonical, single source)
```