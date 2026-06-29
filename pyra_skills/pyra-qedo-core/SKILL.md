---
name: pyra-qedo-core
description: Quality-Evidence Decision Orchestration for replacing Swarmcore-style swarm language with deterministic QEDO routing. Use for: agent action routing, multi-agent decisions, code mutation proposals, p_101 orchestration, QEDO scoring, and deciding PASS/HOLD/FAIL before Pyraclaw work proceeds.
---

# Pyra QEDO Core

Use this skill when a Pyraclaw task needs to replace Swarmcore with **QEDO: Quality-Evidence Decision Orchestration**. Treat QEDO as a deterministic governance and routing method, not as an uncontrolled swarm or autonomous consciousness claim.

## Operating sequence

1. Classify the request as `code_change`, `runtime_job`, `evidence_action`, `deployment`, `external_collaboration`, or `protected_action`.
2. Build a QEDO decision record with quality, evidence, delta, and oversight dimensions.
3. Route the record to the correct pyramid layer: `pyra_33` for substrate work, `pyra_101` for orchestration, or `pyra_202` for superstructure changes.
4. Apply RSFS when the request changes code, claims readiness, promotes stage, or affects user-facing behavior.
5. Require an evidence capsule whenever the decision changes files, runtime state, deployment posture, or public claims.
6. Return `PASS`, `HOLD`, or `FAIL`. In `HOLD`, include remediation. In `FAIL`, block the action and record the reason.

## Invariants

Never use Swarmcore as the active orchestration model. Substitute QEDO language and behavior. Never claim live heartbeat, self-awareness, final evidence status, or deployment readiness without observed evidence. Never approve protected actions such as disabling QDP, bypassing RSFS, deleting evidence, changing sovereign ownership, exporting source, or deploying without a gate unless explicit user authorization and repository guard rules permit it.

## Required reference loading

Read `references/qedo_decision_schema.md` when producing a QEDO decision record. Read `references/pyramid_routing.md` when choosing between `pyra_33`, `pyra_101`, and `pyra_202`.
