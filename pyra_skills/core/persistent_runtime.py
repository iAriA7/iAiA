"""Persistent runtime selection for Pyraclaw pyra_skills.

This module encodes the persistent-computing guidance as a deterministic planner.
It never provisions infrastructure; it only classifies needs, records risks, and
marks confirmation requirements for later human-approved execution.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Any, List


@dataclass(frozen=True)
class RuntimePlan:
    runtime_class: str
    reason: str
    persistence_required: bool
    secrets_required: bool
    confirmation_required: bool
    preflight: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return self.__dict__.copy()


class PersistentRuntimePlanner:
    def choose(
        self,
        *,
        needs_background_jobs: bool = False,
        needs_database: bool = False,
        needs_auth: bool = False,
        needs_public_ui: bool = False,
        needs_gpu: bool = False,
        needs_fixed_network: bool = False,
        needs_docker: bool = False,
        uses_secrets: bool = False,
        temporary_only: bool = True,
    ) -> RuntimePlan:
        if needs_gpu:
            runtime = 'persistent_gpu_substrate'
            reason = 'GPU workload requires verified hardware and p_33 substrate evidence.'
        elif needs_docker or needs_fixed_network or needs_background_jobs:
            runtime = 'persistent_vm_or_docker_service'
            reason = 'Background service, custom runtime, or fixed networking is required.'
        elif needs_database or needs_auth:
            runtime = 'web_db_user_app'
            reason = 'Authenticated or database-backed application state is required.'
        elif needs_public_ui:
            runtime = 'web_static_app'
            reason = 'Public UI is needed without server-side secrets.'
        elif temporary_only:
            runtime = 'sandbox_ephemeral'
            reason = 'Temporary inspection/generation can remain in the sandbox.'
        else:
            runtime = 'edge_agent_or_durable_object'
            reason = 'Lightweight durable state or tool routing is required without a full VM.'

        persistent = runtime != 'sandbox_ephemeral'
        confirmation = persistent or needs_gpu or uses_secrets or needs_public_ui
        preflight = [
            'credential_scan',
            'rollback_plan',
            'health_check',
            'evidence_capsule',
        ]
        if needs_gpu:
            preflight.extend(['hardware_verification', 'p33_heartbeat_observation'])
        if uses_secrets:
            preflight.append('secret_storage_review')
        return RuntimePlan(runtime, reason, persistent, uses_secrets, confirmation, preflight)
