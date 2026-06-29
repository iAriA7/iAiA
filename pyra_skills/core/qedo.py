"""QEDO: Quality-Evidence Decision Orchestration.

QEDO substitutes Swarmcore with a deterministic record-and-route discipline for
agent decisions, code changes, runtime work, and protected actions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Any, List, Mapping
from uuid import uuid4
from datetime import datetime, timezone

PROTECTED_ACTIONS = {
    'modify_qdp_config', 'disable_qdp', 'bypass_rsfs_gate',
    'modify_rsfs_thresholds', 'disable_compliance', 'modify_sovereign_constants',
    'delete_evidence', 'modify_audit_log', 'change_sovereign_owner',
    'deploy_without_gate', 'disable_monitoring', 'modify_network_policy',
    'export_source_code', 'transfer_ip',
}


@dataclass(frozen=True)
class QEDODecision:
    artifact: str
    request_type: str
    pyramid_layer: str
    gate: str
    quality_score: float
    evidence_score: float
    delta_risk: float
    oversight_required: bool
    protected_action: bool
    remediation: List[str] = field(default_factory=list)
    decision_id: str = field(default_factory=lambda: str(uuid4())[:12])
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            'decision_id': self.decision_id,
            'created_at': self.created_at,
            'artifact': self.artifact,
            'request_type': self.request_type,
            'pyramid_layer': self.pyramid_layer,
            'gate': self.gate,
            'quality_score': round(self.quality_score, 4),
            'evidence_score': round(self.evidence_score, 4),
            'delta_risk': round(self.delta_risk, 4),
            'oversight_required': self.oversight_required,
            'protected_action': self.protected_action,
            'remediation': self.remediation,
        }


class QEDOEngine:
    def decide(
        self,
        artifact: str,
        request_type: str,
        scores: Mapping[str, float] | None = None,
        action: str | None = None,
        layer_hint: str | None = None,
        evidence_present: bool = False,
        external_side_effect: bool = False,
    ) -> QEDODecision:
        scores = scores or {}
        quality = self._score(scores.get('quality', scores.get('correctness', 0.0)))
        evidence = self._score(scores.get('evidence', scores.get('evidence_quality', 0.0)))
        delta = self._score(scores.get('delta_risk', 0.5))
        protected = (action or request_type) in PROTECTED_ACTIONS
        oversight = protected or external_side_effect or request_type in {'deployment', 'external_collaboration'}
        layer = layer_hint or self.route_layer(request_type=request_type, action=action)

        remediation: List[str] = []
        if protected:
            gate = 'HOLD'
            remediation.append('Protected action requires explicit authorization and guard review.')
        elif quality >= 0.85 and evidence >= 0.85 and delta <= 0.35 and evidence_present:
            gate = 'PASS'
        elif quality >= 0.70 and evidence >= 0.60 and delta <= 0.70:
            gate = 'HOLD'
            if not evidence_present:
                remediation.append('Attach or generate an evidence capsule before promotion.')
            remediation.append('Resolve near-threshold quality/evidence/delta items before execution.')
        else:
            gate = 'FAIL'
            remediation.append('Insufficient quality, evidence, or risk posture for QEDO approval.')

        if oversight and gate == 'PASS':
            gate = 'HOLD'
            remediation.append('Human confirmation is required because the action has protected or external side effects.')

        return QEDODecision(
            artifact=artifact,
            request_type=request_type,
            pyramid_layer=layer,
            gate=gate,
            quality_score=quality,
            evidence_score=evidence,
            delta_risk=delta,
            oversight_required=oversight,
            protected_action=protected,
            remediation=remediation,
        )

    @staticmethod
    def route_layer(request_type: str, action: str | None = None) -> str:
        token = f'{request_type} {action or ""}'.lower()
        if any(k in token for k in ['heartbeat', 'dispatch', 'substrate', 'runtime_job', 'gpu', 'p33']):
            return 'pyra_33'
        if any(k in token for k in ['superstructure', 'self', 'ontology', 'release', 'compliance', 'protected']):
            return 'pyra_202'
        return 'pyra_101'

    @staticmethod
    def _score(value: float | int | None) -> float:
        return max(0.0, min(1.0, float(value or 0.0)))
