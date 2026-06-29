"""Manus/API orchestration contracts for Pyraclaw pyra_skills.

The helpers produce safe workflow descriptors for task/project automation. They
do not perform network calls or connector mutations by themselves.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Any, List
from uuid import uuid4


@dataclass(frozen=True)
class ManusWorkflowContract:
    name: str
    input_contract: Dict[str, str]
    action_contract: List[str]
    evidence_contract: List[str]
    rollback_contract: List[str]
    connector_required: bool = False
    confirmation_required: bool = False
    workflow_id: str = field(default_factory=lambda: str(uuid4())[:12])

    def to_dict(self) -> Dict[str, Any]:
        return {
            'workflow_id': self.workflow_id,
            'name': self.name,
            'input_contract': self.input_contract,
            'action_contract': self.action_contract,
            'evidence_contract': self.evidence_contract,
            'rollback_contract': self.rollback_contract,
            'connector_required': self.connector_required,
            'confirmation_required': self.confirmation_required,
        }


class ManusAPIOrchestrationPlanner:
    def plan(self, name: str, *, connector_required: bool = False, external_side_effect: bool = False, scheduled: bool = False) -> ManusWorkflowContract:
        actions = ['validate_input', 'execute_bounded_task', 'record_result']
        if scheduled:
            actions.insert(0, 'define_immediate_execution_prompt')
        evidence = ['qedo_decision_record', 'rsfs_gate_if_consequential', 'evidence_capsule_for_outputs']
        rollback = ['stop_condition', 'idempotency_key', 'manual_recovery_note']
        if connector_required:
            actions.insert(0, 'inspect_connector_availability')
        return ManusWorkflowContract(
            name=name,
            input_contract={'objective': 'required', 'scope': 'required', 'sensitive_actions': 'explicitly_marked'},
            action_contract=actions,
            evidence_contract=evidence,
            rollback_contract=rollback,
            connector_required=connector_required,
            confirmation_required=external_side_effect,
        )
