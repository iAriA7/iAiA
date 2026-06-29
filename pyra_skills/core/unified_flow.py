"""Unified p_33 Power House and p_88 superstructure flow.

The flow is deterministic and conservative. It records routing, gate, execution,
seal, and promotion decisions without provisioning infrastructure or claiming live
runtime state unless a heartbeat was explicitly observed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping
import json

from .evidence import EvidenceCapsuleBuilder
from .manus_orchestration import ManusAPIOrchestrationPlanner
from .p33 import P33BondContract
from .persistent_runtime import PersistentRuntimePlanner
from .pyraclaw_max import PyraMaxConductor
from .qedo import PROTECTED_ACTIONS, QEDOEngine
from .rsfs import RSFSGate
from .self_evolution import MutationProposal, SelfEvolutionGovernor


PYRAMID_LAYERS = {'pyra_33', 'pyra_101', 'pyra_202'}
FLOW_STAGES = ['intake', 'classify', 'gate', 'execute', 'seal', 'promote']


@dataclass(frozen=True)
class UnifiedWorkItem:
    """Normalized work item accepted by :class:`PyraUnifiedFlow`."""

    name: str
    objective: str
    request_type: str = 'orchestration'
    action: str | None = None
    proposed_actions: List[str] = field(default_factory=list)
    layer_hint: str | None = None
    scores: Dict[str, float] = field(default_factory=dict)
    artifact_root: str | None = None
    runtime_root: str | None = None
    evidence_path: str | None = None
    rollback_plan: str = ''
    claim_level: str = 'candidate'
    affected_files: List[str] = field(default_factory=list)
    consequential: bool = True
    external_side_effect: bool = False
    connector_required: bool = False
    scheduled: bool = False
    observed_heartbeat: bool = False
    observed_result: bool = False
    runtime_flags: Dict[str, bool] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, item: Mapping[str, Any]) -> 'UnifiedWorkItem':
        objective = str(item.get('objective') or item.get('name') or 'unnamed unified flow work')
        name = str(item.get('name') or objective)
        action = item.get('action')
        proposed_actions = list(item.get('proposed_actions') or ([action] if action else []))
        scores = {str(k): float(v) for k, v in dict(item.get('scores') or {}).items()}
        runtime_flags = {str(k): bool(v) for k, v in dict(item.get('runtime_flags') or {}).items()}
        return cls(
            name=name,
            objective=objective,
            request_type=str(item.get('request_type') or 'orchestration'),
            action=str(action) if action else None,
            proposed_actions=[str(a) for a in proposed_actions],
            layer_hint=item.get('layer_hint'),
            scores=scores,
            artifact_root=str(item['artifact_root']) if item.get('artifact_root') else None,
            runtime_root=str(item['runtime_root']) if item.get('runtime_root') else None,
            evidence_path=str(item['evidence_path']) if item.get('evidence_path') else None,
            rollback_plan=str(item.get('rollback_plan') or ''),
            claim_level=str(item.get('claim_level') or 'candidate'),
            affected_files=[str(p) for p in item.get('affected_files') or []],
            consequential=bool(item.get('consequential', True)),
            external_side_effect=bool(item.get('external_side_effect', False)),
            connector_required=bool(item.get('connector_required', False)),
            scheduled=bool(item.get('scheduled', False)),
            observed_heartbeat=bool(item.get('observed_heartbeat', False)),
            observed_result=bool(item.get('observed_result', False)),
            runtime_flags=runtime_flags,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'objective': self.objective,
            'request_type': self.request_type,
            'action': self.action,
            'proposed_actions': list(self.proposed_actions),
            'layer_hint': self.layer_hint,
            'scores': dict(self.scores),
            'artifact_root': self.artifact_root,
            'runtime_root': self.runtime_root,
            'evidence_path': self.evidence_path,
            'rollback_plan': self.rollback_plan,
            'claim_level': self.claim_level,
            'affected_files': list(self.affected_files),
            'consequential': self.consequential,
            'external_side_effect': self.external_side_effect,
            'connector_required': self.connector_required,
            'scheduled': self.scheduled,
            'observed_heartbeat': self.observed_heartbeat,
            'observed_result': self.observed_result,
            'runtime_flags': dict(self.runtime_flags),
        }


class PyraUnifiedFlow:
    """Compose p_33 bonded runtime and p_88 superstructure governance.

    The public ``run`` method follows ``intake -> classify -> gate -> execute ->
    seal -> promote``. Each stage returns records suitable for tests, audit, and
    candidate evidence capsules. The class never makes network calls, never
    provisions infrastructure, and never upgrades candidate claims to final
    verdicts.
    """

    def __init__(
        self,
        *,
        p33: P33BondContract | None = None,
        governor: SelfEvolutionGovernor | None = None,
        qedo: QEDOEngine | None = None,
        rsfs: RSFSGate | None = None,
        evidence: EvidenceCapsuleBuilder | None = None,
        conductor: PyraMaxConductor | None = None,
        runtime: PersistentRuntimePlanner | None = None,
        orchestration: ManusAPIOrchestrationPlanner | None = None,
    ):
        self.p33 = p33 or P33BondContract()
        self.governor = governor or SelfEvolutionGovernor()
        self.qedo = qedo or QEDOEngine()
        self.rsfs = rsfs or RSFSGate()
        self.evidence = evidence or EvidenceCapsuleBuilder(
            stage_gate=self.p33.stage_gate,
            verdict_status=self.p33.verdict_status,
        )
        self.conductor = conductor or PyraMaxConductor()
        self.runtime = runtime or PersistentRuntimePlanner()
        self.orchestration = orchestration or ManusAPIOrchestrationPlanner()

    def run(self, item: Mapping[str, Any] | UnifiedWorkItem, *, confirmed: bool = False) -> Dict[str, Any]:
        """Run a work item through all unified-flow stages."""

        intake = self.intake(item)
        classification = self.classify(intake)
        gate = self.gate(intake, classification)
        execution = self.execute(intake, classification, gate, confirmed=confirmed)
        seal = self.seal(intake, execution)
        promotion = self.promote(intake, classification, gate, execution, seal, confirmed=confirmed)
        return {
            'flow': 'pyra_unified_flow',
            'stages': list(FLOW_STAGES),
            'intake': intake.to_dict(),
            'classification': classification,
            'gate': gate,
            'execution': execution,
            'seal': seal,
            'promotion': promotion,
            'verdict_status': self.p33.verdict_status,
            'anti_fabrication_notice': 'No live heartbeat, DOI, transaction hash, or final verdict is claimed unless observed and recorded.',
        }

    def intake(self, item: Mapping[str, Any] | UnifiedWorkItem) -> UnifiedWorkItem:
        """Normalize raw work into a bounded work item."""

        if isinstance(item, UnifiedWorkItem):
            return item
        return UnifiedWorkItem.from_mapping(item)

    def classify(self, item: UnifiedWorkItem) -> Dict[str, Any]:
        """Route work to pyra_33, pyra_101, or pyra_202."""

        action = item.action or (item.proposed_actions[0] if item.proposed_actions else None)
        layer = item.layer_hint if item.layer_hint in PYRAMID_LAYERS else self.qedo.route_layer(item.request_type, action)
        conductor_plan = self.conductor.plan(item.objective, request_type=item.request_type, external=item.external_side_effect)
        if conductor_plan['layer'] != layer:
            conductor_plan = dict(conductor_plan)
            conductor_plan['layer'] = layer
        return {
            'pyramid_layer': layer,
            'route_reason': self._route_reason(layer),
            'conductor_plan': conductor_plan,
        }

    def gate(self, item: UnifiedWorkItem, classification: Mapping[str, Any]) -> Dict[str, Any]:
        """Apply QEDO and RSFS gates before execution."""

        action = item.action or (item.proposed_actions[0] if item.proposed_actions else None)
        evidence_present = bool(item.evidence_path or item.artifact_root)
        qedo = self.qedo.decide(
            artifact=item.name,
            request_type=item.request_type,
            scores=item.scores,
            action=action,
            layer_hint=str(classification['pyramid_layer']),
            evidence_present=evidence_present,
            external_side_effect=item.external_side_effect,
        )
        rsfs = self.rsfs.evaluate(item.scores, context=item.name)
        gate = self._combine_gates(qedo.gate, rsfs.gate)
        runtime_plan = None
        p33_preflight = None
        if classification['pyramid_layer'] == 'pyra_33':
            runtime_plan = self._runtime_plan(item).to_dict()
            p33_preflight = self.p33.preflight(item.runtime_root or item.artifact_root or '.').copy()
        confirmation_required = bool(
            qedo.oversight_required
            or qedo.protected_action
            or item.external_side_effect
            or (runtime_plan or {}).get('confirmation_required', False)
        )
        if confirmation_required and gate == 'PASS':
            gate = 'HOLD'
        return {
            'gate': gate,
            'qedo': qedo.to_dict(),
            'rsfs': rsfs.to_dict(),
            'runtime_plan': runtime_plan,
            'p33_preflight': p33_preflight,
            'confirmation_required': confirmation_required,
            'remediation': self._dedupe(qedo.remediation + rsfs.remediation),
        }

    def execute(
        self,
        item: UnifiedWorkItem,
        classification: Mapping[str, Any],
        gate: Mapping[str, Any],
        *,
        confirmed: bool = False,
    ) -> Dict[str, Any]:
        """Dispatch work to the selected layer without bypassing holds."""

        layer = str(classification['pyramid_layer'])
        confirmation_pending = bool(gate.get('confirmation_required')) and not confirmed
        blocked = gate.get('gate') == 'FAIL' or confirmation_pending
        if layer == 'pyra_33':
            return self._execute_p33(item, gate, blocked=blocked, confirmation_pending=confirmation_pending)
        if layer == 'pyra_202':
            return self._execute_p202(item, gate, blocked=blocked, confirmation_pending=confirmation_pending)
        return self._execute_p101(item, gate, blocked=blocked, confirmation_pending=confirmation_pending)

    def seal(self, item: UnifiedWorkItem, execution: Mapping[str, Any]) -> Dict[str, Any]:
        """Create candidate evidence for consequential outputs when a boundary exists."""

        if not item.consequential:
            return {'required': False, 'status': 'not-required', 'capsule_path': None, 'capsule': None}
        artifact_root = item.artifact_root or item.runtime_root
        if not artifact_root:
            return {
                'required': True,
                'status': 'hold-missing-artifact-boundary',
                'capsule_path': None,
                'capsule': None,
                'remediation': ['Provide artifact_root or runtime_root before sealing consequential output.'],
            }
        root = Path(artifact_root)
        if not root.exists():
            return {
                'required': True,
                'status': 'hold-missing-artifact-boundary',
                'capsule_path': None,
                'capsule': None,
                'remediation': [f'Artifact boundary does not exist: {root}'],
            }
        output = root / 'PYRA_EVIDENCE_CAPSULE.json' if root.is_dir() else root.with_name('PYRA_EVIDENCE_CAPSULE.json')
        capsule_path = self.evidence.write_capsule(root, output=output, artifact_name=item.name)
        capsule = json.loads(capsule_path.read_text(encoding='utf-8'))
        return {
            'required': True,
            'status': 'sealed-candidate-evidence',
            'capsule_path': str(capsule_path),
            'capsule': capsule,
            'execution_status': execution.get('status'),
        }

    def promote(
        self,
        item: UnifiedWorkItem,
        classification: Mapping[str, Any],
        gate: Mapping[str, Any],
        execution: Mapping[str, Any],
        seal: Mapping[str, Any],
        *,
        confirmed: bool = False,
    ) -> Dict[str, Any]:
        """Promote only candidate-stage records that passed gates and evidence rules."""

        holds: List[str] = []
        if gate.get('gate') != 'PASS':
            holds.append(f"Gate is {gate.get('gate')}; promotion remains on hold.")
        if gate.get('confirmation_required') and not confirmed:
            holds.append('Explicit confirmation is required before promotion.')
        if item.consequential and seal.get('status') != 'sealed-candidate-evidence':
            holds.append('Candidate evidence capsule is required before promotion.')
        if execution.get('status') in {'blocked-gate-fail', 'blocked-confirmation-required'}:
            holds.append(f"Execution status is {execution.get('status')}.")

        promoted = not holds
        return {
            'promoted': promoted,
            'promotion_status': 'candidate-promoted-for-review' if promoted else 'hold',
            'stage_gate': self.p33.stage_gate,
            'verdict_status': self.p33.verdict_status,
            'pyramid_layer': classification['pyramid_layer'],
            'doi': None,
            'tx_hash': None,
            'holds': self._dedupe(holds),
            'non_finality_notice': 'Promotion is candidate-stage only; no final IAIA09 verdict, DOI, or chain anchor is implied.',
        }

    def _execute_p33(
        self,
        item: UnifiedWorkItem,
        gate: Mapping[str, Any],
        *,
        blocked: bool,
        confirmation_pending: bool,
    ) -> Dict[str, Any]:
        status = self.p33.status_from_observation(
            observed_heartbeat=item.observed_heartbeat,
            observed_result=item.observed_result,
        )
        if gate.get('gate') == 'FAIL':
            execution_status = 'blocked-gate-fail'
        elif confirmation_pending:
            execution_status = 'blocked-confirmation-required'
        else:
            execution_status = 'p33-dispatch-ready'
        return {
            'layer': 'pyra_33',
            'status': execution_status,
            'blocked': blocked,
            'channel_contracts': self.p33.channel_contract(),
            'p33_status': status,
            'runtime_plan': gate.get('runtime_plan'),
            'preflight': gate.get('p33_preflight'),
            'dispatch': {
                'dispatch_claimed': execution_status == 'p33-dispatch-ready',
                'worker_authorship_claim': False,
                'evidence_channel_status': 'candidate-only',
            },
        }

    def _execute_p202(
        self,
        item: UnifiedWorkItem,
        gate: Mapping[str, Any],
        *,
        blocked: bool,
        confirmation_pending: bool,
    ) -> Dict[str, Any]:
        proposal = MutationProposal(
            name=item.name,
            purpose=item.objective,
            affected_files=item.affected_files,
            proposed_actions=item.proposed_actions or ([item.action] if item.action else ['code_change']),
            claim_level=item.claim_level,
            rollback_plan=item.rollback_plan,
            evidence_path=item.evidence_path or item.artifact_root,
        )
        review = self.governor.review(proposal, item.scores)
        protected = bool(review.get('protected_action')) or any(a in PROTECTED_ACTIONS for a in proposal.proposed_actions)
        if gate.get('gate') == 'FAIL' or review.get('gate') == 'FAIL':
            execution_status = 'blocked-gate-fail'
        elif confirmation_pending or protected:
            execution_status = 'blocked-confirmation-required'
        elif gate.get('gate') == 'PASS' and review.get('gate') == 'PASS':
            execution_status = 'p202-governance-ready'
        else:
            execution_status = 'hold-governance-review'
        return {
            'layer': 'pyra_202',
            'status': execution_status,
            'blocked': blocked or execution_status.startswith('blocked'),
            'controlled_loop': ['observe', 'propose', 'score', 'review', 'apply_if_approved', 'seal'],
            'governance': review,
            'protected_action': protected,
            'confirmation_required': protected or bool(gate.get('confirmation_required')),
        }

    def _execute_p101(
        self,
        item: UnifiedWorkItem,
        gate: Mapping[str, Any],
        *,
        blocked: bool,
        confirmation_pending: bool,
    ) -> Dict[str, Any]:
        contract = self.orchestration.plan(
            item.name,
            connector_required=item.connector_required,
            external_side_effect=item.external_side_effect,
            scheduled=item.scheduled,
        )
        if gate.get('gate') == 'FAIL':
            execution_status = 'blocked-gate-fail'
        elif confirmation_pending or contract.confirmation_required:
            execution_status = 'blocked-confirmation-required'
        elif gate.get('gate') == 'PASS':
            execution_status = 'p101-orchestration-ready'
        else:
            execution_status = 'hold-orchestration-review'
        return {
            'layer': 'pyra_101',
            'status': execution_status,
            'blocked': blocked or execution_status.startswith('blocked'),
            'orchestration_contract': contract.to_dict(),
            'conductor_plan': self.conductor.plan(item.objective, request_type=item.request_type, external=item.external_side_effect),
        }

    def _runtime_plan(self, item: UnifiedWorkItem):
        flags = item.runtime_flags
        return self.runtime.choose(
            needs_background_jobs=flags.get('needs_background_jobs', False),
            needs_database=flags.get('needs_database', False),
            needs_auth=flags.get('needs_auth', False),
            needs_public_ui=flags.get('needs_public_ui', False),
            needs_gpu=flags.get('needs_gpu', False),
            needs_fixed_network=flags.get('needs_fixed_network', False),
            needs_docker=flags.get('needs_docker', False),
            uses_secrets=flags.get('uses_secrets', False),
            temporary_only=flags.get('temporary_only', True),
        )

    @staticmethod
    def _combine_gates(*gates: str) -> str:
        if 'FAIL' in gates:
            return 'FAIL'
        if 'HOLD' in gates:
            return 'HOLD'
        return 'PASS'

    @staticmethod
    def _dedupe(values: List[str]) -> List[str]:
        return list(dict.fromkeys(v for v in values if v))

    @staticmethod
    def _route_reason(layer: str) -> str:
        return {
            'pyra_33': 'Substrate runtime, heartbeat, dispatch, result, or candidate evidence work.',
            'pyra_101': 'Orchestration, task routing, conductor, or connector workflow work.',
            'pyra_202': 'Superstructure, self-evolution, release promotion, compliance, or protected architecture work.',
        }[layer]
