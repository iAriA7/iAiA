# QEDO Decision Schema

A QEDO decision record should include `decision_id`, `artifact`, `request_type`, `pyramid_layer`, `quality_score`, `evidence_score`, `delta_risk`, `oversight_required`, `protected_action`, `gate`, `remediation`, and `evidence_capsule_path` when available.

| Dimension | Meaning | Conservative scoring rule |
|---|---|---|
| Quality | Correctness, completeness, and coherence of the proposed action | Lower the score when tests, source alignment, or acceptance criteria are missing. |
| Evidence | Availability and strength of supporting artifacts | Missing logs, hashes, or source references should force HOLD or FAIL. |
| Delta | Risk introduced by the change | Runtime, deployment, or protected-architecture changes have higher delta risk. |
| Oversight | Human or sovereign review need | External posting, deployment, secret use, and protected actions require review. |
