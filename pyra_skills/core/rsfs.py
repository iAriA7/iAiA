"""RSFS gate implementation for pyra_skills.

The gate is intentionally conservative. Missing dimensions score as zero, and
security/compliance weaknesses cannot be offset by unrelated strengths.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, Any, List

RSFS_THRESHOLDS: Dict[str, float] = {
    'correctness': 0.85,
    'alignment': 0.88,
    'stability': 0.82,
    'ui_integrity': 0.80,
    'deploy_readiness': 0.78,
    'evidence_quality': 0.85,
    'security_posture': 0.90,
    'compliance_gate': 0.80,
}

CRITICAL_DIMENSIONS = {'security_posture', 'compliance_gate', 'evidence_quality'}


@dataclass(frozen=True)
class RSFSResult:
    gate: str
    dimensions: Dict[str, Dict[str, Any]]
    remediation: List[str] = field(default_factory=list)
    override_allowed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'gate': self.gate,
            'dimensions': self.dimensions,
            'remediation': self.remediation,
            'override_allowed': self.override_allowed,
        }


class RSFSGate:
    def __init__(self, thresholds: Mapping[str, float] | None = None):
        self.thresholds = dict(thresholds or RSFS_THRESHOLDS)

    def evaluate(self, scores: Mapping[str, float], context: str = '') -> RSFSResult:
        dimensions: Dict[str, Dict[str, Any]] = {}
        remediation: List[str] = []
        all_pass = True
        critical_fail = False

        for dim, threshold in self.thresholds.items():
            raw = float(scores.get(dim, 0.0) or 0.0)
            score = max(0.0, min(1.0, raw))
            passed = score >= threshold
            dimensions[dim] = {
                'score': round(score, 4),
                'threshold': threshold,
                'passed': passed,
                'missing': dim not in scores,
            }
            if not passed:
                all_pass = False
                if dim in CRITICAL_DIMENSIONS and score < threshold:
                    critical_fail = score < threshold * 0.9
                remediation.append(self._remediation(dim, context))

        if all_pass:
            gate = 'PASS'
        elif critical_fail:
            gate = 'FAIL'
        elif any(v['score'] >= v['threshold'] * 0.9 for v in dimensions.values() if not v['passed']):
            gate = 'HOLD'
        else:
            gate = 'FAIL'

        return RSFSResult(gate=gate, dimensions=dimensions, remediation=remediation)

    @staticmethod
    def _remediation(dim: str, context: str) -> str:
        base = {
            'correctness': 'Add deterministic tests, source alignment, or acceptance criteria.',
            'alignment': 'Restate the objective and remove unsupported or off-canon claims.',
            'stability': 'Add rollback, idempotency, error handling, and dependency checks.',
            'ui_integrity': 'Validate operator/institutional UI language and interaction states.',
            'deploy_readiness': 'Add deployment preflight, health checks, and rollback evidence.',
            'evidence_quality': 'Create a deterministic evidence capsule and manifest.',
            'security_posture': 'Remove secrets, block protected actions, and require confirmation.',
            'compliance_gate': 'Downgrade final claims and require explicit compliance review.',
        }.get(dim, 'Provide additional evidence and review.')
        return f'{dim}: {base}' + (f' Context: {context}' if context else '')
