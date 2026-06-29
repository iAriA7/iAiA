"""Controlled self-evolution and ontological change governance."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Dict, Any
from .qedo import QEDOEngine, PROTECTED_ACTIONS
from .rsfs import RSFSGate

CLAIM_LEVELS = {'observed', 'derived', 'candidate', 'speculative', 'forbidden'}
FORBIDDEN_CLAIM_MARKERS = {
    'literal consciousness', 'final compliance', 'guaranteed patent',
    'verified live without heartbeat', 'hardware monopoly', 'fabricated doi',
    'fabricated transaction hash',
}


@dataclass(frozen=True)
class MutationProposal:
    name: str
    purpose: str
    affected_files: List[str]
    proposed_actions: List[str]
    claim_level: str = 'candidate'
    rollback_plan: str = ''
    evidence_path: str | None = None


class SelfEvolutionGovernor:
    def __init__(self):
        self.qedo = QEDOEngine()
        self.rsfs = RSFSGate()

    def review(self, proposal: MutationProposal, rsfs_scores: Dict[str, float] | None = None) -> Dict[str, Any]:
        protected = any(action in PROTECTED_ACTIONS for action in proposal.proposed_actions)
        forbidden_claim = proposal.claim_level == 'forbidden' or self._contains_forbidden_claim(proposal)
        qedo = self.qedo.decide(
            artifact=proposal.name,
            request_type='superstructure' if protected else 'code_change',
            scores={'quality': (rsfs_scores or {}).get('correctness', 0.0), 'evidence': (rsfs_scores or {}).get('evidence_quality', 0.0), 'delta_risk': 0.8 if protected else 0.45},
            action=proposal.proposed_actions[0] if proposal.proposed_actions else None,
            layer_hint='pyra_202',
            evidence_present=bool(proposal.evidence_path),
            external_side_effect=False,
        )
        rsfs = self.rsfs.evaluate(rsfs_scores or {}, context=proposal.name)

        gate = 'PASS'
        holds: List[str] = []
        if forbidden_claim:
            gate = 'FAIL'
            holds.append('Proposal contains forbidden or unsupported claim language.')
        if protected:
            gate = 'HOLD' if gate != 'FAIL' else gate
            holds.append('Protected self-evolution action requires explicit review.')
        if rsfs.gate != 'PASS' or qedo.gate != 'PASS':
            gate = 'FAIL' if 'FAIL' in {rsfs.gate, qedo.gate} else 'HOLD'
            holds.extend(rsfs.remediation)
            holds.extend(qedo.remediation)
        if not proposal.rollback_plan:
            gate = 'HOLD' if gate != 'FAIL' else gate
            holds.append('Add a rollback plan before applying mutation.')

        return {
            'proposal': proposal.__dict__,
            'gate': gate,
            'protected_action': protected,
            'qedo': qedo.to_dict(),
            'rsfs': rsfs.to_dict(),
            'holds': list(dict.fromkeys(holds)),
        }

    @staticmethod
    def _contains_forbidden_claim(proposal: MutationProposal) -> bool:
        text = ' '.join([proposal.name, proposal.purpose, proposal.claim_level]).lower()
        return any(marker in text for marker in FORBIDDEN_CLAIM_MARKERS)
