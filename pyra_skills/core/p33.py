"""p33 bonded runtime channel contracts and preflight helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List
import json

CHANNELS = {
    'heartbeat': 'Observed pulse or local journal; no observed pulse means no verified live claim.',
    'dispatch': 'Jobs authored elsewhere and claimed by worker; worker is not the authoring agent.',
    'result': 'Outcome envelope for each claimed job; failed jobs are not acknowledged as success.',
    'evidence': 'Candidate evidence leaves only; no final verdict is implied.',
}


@dataclass
class P33BondContract:
    substrate_id: str = 'substrate:powerhouse:unverified'
    stage_gate: str = 'POC'
    verdict_status: str = 'candidate-pending-iaia09-verdict'

    def channel_contract(self) -> Dict[str, str]:
        return dict(CHANNELS)

    def status_from_observation(self, observed_heartbeat: bool, observed_result: bool = False) -> Dict[str, Any]:
        return {
            'substrate_id': self.substrate_id,
            'verified_live': bool(observed_heartbeat),
            'observed_result': bool(observed_result),
            'status_language': 'verified-live' if observed_heartbeat else 'not-verified-live',
            'anti_fabrication_notice': 'No live claim without observed heartbeat.',
        }

    def preflight(self, root: str | Path) -> Dict[str, Any]:
        root = Path(root)
        findings: List[str] = []
        json_ok = True
        for p in sorted(root.rglob('*.json')) if root.exists() else []:
            try:
                json.loads(p.read_text(encoding='utf-8'))
            except Exception as exc:
                json_ok = False
                findings.append(f'Invalid JSON: {p}: {exc}')
        return {
            'root': str(root),
            'exists': root.exists(),
            'json_ok': json_ok,
            'credential_scan_required': True,
            'hardware_verification_required': True,
            'evidence_destination_required': True,
            'findings': findings,
        }
