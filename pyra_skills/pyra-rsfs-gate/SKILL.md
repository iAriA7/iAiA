---
name: pyra-rsfs-gate
description: RSFS gate application for Pyraclaw code, runtime, documentation, and deployment readiness. Use for: p_88/p_33 scoring, release gates, remediation planning, compliance review, security posture, evidence quality, and PASS/HOLD/FAIL decisions.
---

# Pyra RSFS Gate

Use this skill whenever Pyraclaw work must be scored before it proceeds. RSFS is the fail-closed gate for code evolution, runtime claims, deployment readiness, and p_88 superstructure promotion.

## Operating sequence

1. Identify the artifact being scored and the proposed transition.
2. Score the eight RSFS dimensions: correctness, alignment, stability, UI integrity, deploy readiness, evidence quality, security posture, and compliance gate.
3. Apply thresholds from `references/rsfs_thresholds.md` unless the repository provides stricter current values.
4. Emit `PASS` only when every dimension meets threshold. Emit `HOLD` when remediation can plausibly raise near-threshold dimensions. Emit `FAIL` when critical dimensions are materially below threshold or evidence is missing.
5. Attach remediation steps to every non-pass result.
6. Require a QDP/Q-EJMF evidence capsule for any stage promotion, release claim, deployment plan, or protected architecture change.

## Invariants

Do not invent scores. If evidence is unavailable, score the affected dimensions conservatively and mark them as missing. Do not allow a lower score in security posture or compliance gate to be offset by a high score elsewhere. Do not treat RSFS as advisory when the action affects runtime, source, evidence, or public claims.

## Required reference loading

Read `references/rsfs_thresholds.md` when scoring. Read `references/remediation_matrix.md` when producing a hold-state repair plan.
