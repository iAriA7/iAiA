import tempfile
import unittest
from pathlib import Path

from pyra_skills.core import (
    QEDOEngine,
    RSFSGate,
    EvidenceCapsuleBuilder,
    SelfEvolutionGovernor,
    MutationProposal,
    P33BondContract,
    PyraMaxConductor,
    PersistentRuntimePlanner,
    ManusAPIOrchestrationPlanner,
)


class PyraSkillsCoreTests(unittest.TestCase):
    def test_rsfs_pass_and_fail(self):
        scores = {k: 0.95 for k in RSFSGate().thresholds}
        self.assertEqual(RSFSGate().evaluate(scores).gate, 'PASS')
        bad = dict(scores)
        bad['security_posture'] = 0.2
        self.assertEqual(RSFSGate().evaluate(bad).gate, 'FAIL')

    def test_qedo_protected_action_holds(self):
        decision = QEDOEngine().decide('guard', 'protected_action', action='disable_qdp', scores={'quality': 1, 'evidence': 1, 'delta_risk': 0.1}, evidence_present=True)
        self.assertEqual(decision.gate, 'HOLD')
        self.assertTrue(decision.protected_action)

    def test_evidence_capsule_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'artifact.txt').write_text('candidate evidence', encoding='utf-8')
            builder = EvidenceCapsuleBuilder()
            out = builder.write_capsule(root)
            result = builder.verify_capsule(root, out)
            self.assertTrue(result['verified'])

    def test_self_evolution_requires_rollback(self):
        proposal = MutationProposal(name='p88 loop', purpose='controlled reflective telemetry', affected_files=['a.py'], proposed_actions=['code_change'])
        result = SelfEvolutionGovernor().review(proposal, {k: 0.95 for k in RSFSGate().thresholds})
        self.assertEqual(result['gate'], 'HOLD')

    def test_p33_no_heartbeat_not_live(self):
        status = P33BondContract().status_from_observation(False)
        self.assertFalse(status['verified_live'])


    def test_persistent_runtime_gpu_requires_confirmation(self):
        plan = PersistentRuntimePlanner().choose(needs_gpu=True, uses_secrets=True, temporary_only=False)
        self.assertEqual(plan.runtime_class, 'persistent_gpu_substrate')
        self.assertTrue(plan.confirmation_required)
        self.assertIn('p33_heartbeat_observation', plan.preflight)

    def test_manus_api_connector_plan(self):
        contract = ManusAPIOrchestrationPlanner().plan('connector workflow', connector_required=True, external_side_effect=True)
        self.assertTrue(contract.connector_required)
        self.assertTrue(contract.confirmation_required)
        self.assertIn('inspect_connector_availability', contract.action_contract)

    def test_pyramax_external_requires_confirmation(self):
        plan = PyraMaxConductor().plan('collaborate on MiniMax', external=True)
        self.assertTrue(plan['requires_confirmation'])


if __name__ == '__main__':
    unittest.main()
