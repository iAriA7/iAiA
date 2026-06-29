# Pyra Unified Flow Contract

The unified flow binds **p_33 Power House bonded runtime** and **p_88 pyramid superstructure** into one conservative sequence: `intake → classify → gate → execute → seal → promote`. It is a coordination contract, not a provisioning shortcut. Every stage records what is known, what is only candidate, and what remains on hold.

| Stage | Input | Output | Hold condition |
|---|---|---|---|
| `intake` | Work item with objective, request type, action, scores, evidence boundary, runtime flags, and observed channel state. | Normalized `UnifiedWorkItem`. | Missing objective, missing evidence boundary for consequential output, or unmarked sensitive action. |
| `classify` | Normalized work item. | Pyramid route: `pyra_33`, `pyra_101`, or `pyra_202`, plus conductor context. | Protected architecture work routed outside `pyra_202`. |
| `gate` | Route, work item scores, action, and evidence presence. | QEDO decision, RSFS result, combined gate, runtime preflight when applicable, and confirmation requirement. | QEDO/RSFS HOLD or FAIL, protected action, external side effect, durable runtime, secrets, or substrate requirements. |
| `execute` | Gate output and selected route. | Layer-specific execution contract. | Gate failure, missing confirmation, or governance review hold. |
| `seal` | Artifact or runtime boundary for consequential output. | Candidate evidence capsule with deterministic hashes. | Missing boundary, missing artifact, or attempt to imply final verdict/DOI/chain anchor. |
| `promote` | Gate, execution, and seal records. | Candidate-stage promotion record with holds or review-ready status. | Any gate hold/fail, missing evidence capsule, unconfirmed protected action, or blocked execution. |

## Layer routing

| Layer | Use for | Execution record |
|---|---|---|
| `pyra_33` | Substrate runtime, heartbeat, dispatch, result, candidate evidence, GPU or Power House work. | `P33BondContract` status, four channel contracts, persistent runtime plan, p33 preflight, and dispatch readiness. |
| `pyra_101` | Multi-agent orchestration, task routing, connector/project workflow, conductor decisions. | `ManusWorkflowContract` plus `PyraMaxConductor` plan. |
| `pyra_202` | Ontological architecture, controlled self-evolution, release promotion, compliance, protected design changes. | `MutationProposal` review through `SelfEvolutionGovernor` with QEDO and RSFS. |

## p_33 channel preservation

The four Power House channels remain separate. A heartbeat is only an observed pulse or journal entry. Dispatch is only a worker claim over a job authored elsewhere. Result is an outcome envelope and does not turn failure into success. Evidence is a candidate leaf and does not imply final verdict.

| Channel | Rule |
|---|---|
| `heartbeat` | No `verified-live` language without `observed_heartbeat=True`. |
| `dispatch` | Do not claim the worker authored the job unless that is separately evidenced. |
| `result` | Do not acknowledge failed, missing, or unobserved results as success. |
| `evidence` | Keep evidence candidate-only unless an actual higher verdict is recorded. |

## p_88 controlled self-evolution

Superstructure changes use the sequence **observe → propose → score → review → apply if approved → seal**. A proposal must include purpose, affected files, proposed actions, claim level, rollback plan, and evidence boundary. Protected actions stay on hold until explicit review confirms the change.

## Evidence and promotion

All consequential outputs require candidate evidence capsules. The default verdict remains `candidate-pending-iaia09-verdict`, and `doi` plus `tx_hash` remain `null` unless externally observed and recorded. Promotion means **candidate-promoted-for-review**, not final approval.

## Anti-fabrication baseline

Do not fabricate live status, observed heartbeat, final verdict, DOI, transaction hash, patent grant, regulatory approval, compliance pass, source-export authority, or hardware benchmark. Downgrade unsupported language to candidate, planned, unverified, or held.
