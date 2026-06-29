---
name: pyra-unified-flow
description: Unified p_33 Power House and p_88 superstructure flow. Use for: intake-to-promotion routing across pyra_33, pyra_101, and pyra_202; p33 heartbeat/dispatch/result/evidence contracts; QEDO/RSFS gates; controlled self-evolution governance; and candidate evidence sealing.
---

# Pyra Unified Flow

Use this skill when a Pyraclaw task must move through a single governed sequence that joins **p_33 Power House bonded runtime** with **p_88 pyramid superstructure** governance. The flow is appropriate for work that may touch substrate execution, orchestration, architecture mutation, release promotion, compliance framing, or consequential evidence output.

The implementation reference is `pyra_skills/core/unified_flow.py`, which exposes `PyraUnifiedFlow`.

## Operating sequence

| Stage | Purpose | Required discipline |
|---|---|---|
| `intake` | Normalize the work item, objective, action, scores, evidence boundary, runtime flags, and observed channel state. | Record observed heartbeat and result state separately. Missing observation remains unverified. |
| `classify` | Route work to `pyra_33`, `pyra_101`, or `pyra_202`. | Use QEDO routing and conductor context; do not route protected architecture work as ordinary orchestration. |
| `gate` | Apply QEDO and RSFS before execution. | Treat protected actions, external side effects, durable runtime, secrets, and GPU substrate work as confirmation-sensitive. |
| `execute` | Produce the selected layer contract. | For `pyra_33`, preserve heartbeat, dispatch, result, and evidence channel separation. For `pyra_202`, use the controlled self-evolution loop. For `pyra_101`, use bounded orchestration contracts. |
| `seal` | Produce candidate evidence capsules for consequential outputs. | Use deterministic evidence manifests with `candidate-pending-iaia09-verdict`; keep DOI and transaction hash unset unless actually recorded. |
| `promote` | Promote only candidate-stage records that have passed gates, confirmation requirements, and evidence requirements. | Promotion is not a final verdict and does not imply live substrate status. |

## Invariants

Never fabricate a live heartbeat, observed result, DOI, transaction hash, final IAIA09 verdict, compliance approval, patent status, or GPU substrate success. If a heartbeat is not observed, state **not verified live**. If a result stream is not observed, keep the result status unverified or candidate-only.

Protected architecture actions require explicit review. This includes changes to QDP, RSFS thresholds, compliance controls, evidence deletion, audit logs, ownership, deployment bypass, monitoring, network policy, source export, or intellectual-property transfer. The flow may record a plan or hold, but it must not silently apply those actions.

Self-evolution must remain controlled and reversible. Use the sequence **observe → propose → score → review → apply if approved → seal**. Mutation proposals must identify purpose, affected files, proposed actions, rollback path, claim level, and evidence boundary.

## Confirmation requirements

Ask for explicit confirmation before live deployment, external posting, connector mutation, credential use, payment, source export, protected architecture changes, durable runtime provisioning, or GPU/Power House dispatch that depends on real substrate state.

## Required reference loading

Read `references/flow_contract.md` before implementing or auditing end-to-end unified-flow behavior.

## Style context

Keep outputs **MINTED_GREEN** and **SURGICAL**: clean, evidence-backed, production-grade, and free of theatrical claims. Patent context: PCT/EP2025/080977 | US 19/541,276. ORCID: 0009-0001-9561-5483.
