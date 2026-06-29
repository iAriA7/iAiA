# RSFS Thresholds

Use these thresholds unless repository code supplies stricter values.

| Dimension | Threshold | Fail-closed note |
|---|---:|---|
| correctness | 0.85 | Missing tests or contradicting source evidence should not pass. |
| alignment | 0.88 | Must align with Pyraclaw purpose, user instruction, and guardrails. |
| stability | 0.82 | Runtime or migration fragility holds the gate. |
| ui_integrity | 0.80 | Required for UI/operator surfaces; otherwise mark not applicable with rationale. |
| deploy_readiness | 0.78 | Live deployment requires preflight and rollback. |
| evidence_quality | 0.85 | Candidate evidence must be deterministic and inspectable. |
| security_posture | 0.90 | Secrets, unsafe execution, or bypass requests fail closed. |
| compliance_gate | 0.80 | Legal/compliance uncertainty holds or fails; do not infer final compliance. |
