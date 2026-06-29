"""pyraclaw_max conductor planning across pyra_33, pyra_101, and pyra_202."""

from __future__ import annotations

from typing import Dict, Any
from .qedo import QEDOEngine
from .p33 import P33BondContract


class PyraMaxConductor:
    def __init__(self):
        self.qedo = QEDOEngine()
        self.p33 = P33BondContract()

    def plan(self, objective: str, request_type: str = 'orchestration', external: bool = False) -> Dict[str, Any]:
        layer = self.qedo.route_layer(request_type, objective)
        decision = self.qedo.decide(
            artifact=objective,
            request_type=request_type,
            scores={'quality': 0.75, 'evidence': 0.65, 'delta_risk': 0.55 if external else 0.35},
            layer_hint=layer,
            evidence_present=False,
            external_side_effect=external,
        )
        plan = {
            'conductor': 'pyraclaw_max',
            'objective': objective,
            'layer': layer,
            'qedo': decision.to_dict(),
            'requires_confirmation': external or decision.oversight_required,
            'next_actions': [
                'Gather evidence for the objective.',
                'Apply RSFS/QEDO gate before execution.',
                'Create evidence capsule for consequential outputs.',
            ],
        }
        if layer == 'pyra_33':
            plan['p33_status'] = self.p33.status_from_observation(observed_heartbeat=False)
        return plan
