import json
import tempfile
import unittest
from pathlib import Path

from pyra_skills.core import PyraUnifiedFlow, RSFSGate


def passing_scores():
    scores = {k: 0.95 for k in RSFSGate().thresholds}
    scores.update({'quality': 0.95, 'evidence': 0.95, 'delta_risk': 0.1})
    return scores


class PyraUnifiedFlowTests(unittest.TestCase):
    def test_substrate_work_routes_through_p33_with_preflight(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'runtime.json').write_text('{"job": "candidate"}', encoding='utf-8')

            result = PyraUnifiedFlow().run({
                'name': 'p33 substrate dispatch',
                'objective': 'validate Power House runtime dispatch boundary',
                'request_type': 'runtime_job',
                'action': 'dispatch_runtime_job',
                'scores': passing_scores(),
                'artifact_root': str(root),
                'runtime_root': str(root),
                'runtime_flags': {'needs_gpu': True, 'uses_secrets': True, 'temporary_only': False},
                'observed_heartbeat': False,
            })

            self.assertEqual(result['classification']['pyramid_layer'], 'pyra_33')
            self.assertIn('preflight', result['execution'])
            self.assertIn('json_ok', result['execution']['preflight'])
            self.assertTrue(result['execution']['preflight']['json_ok'])
            self.assertIn('heartbeat', result['execution']['channel_contracts'])
            self.assertFalse(result['execution']['p33_status']['verified_live'])
            self.assertTrue(result['gate']['runtime_plan']['confirmation_required'])

    def test_superstructure_changes_route_through_p202_with_governance(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'proposal.md').write_text('candidate mutation proposal', encoding='utf-8')

            result = PyraUnifiedFlow().run({
                'name': 'superstructure capsule update',
                'objective': 'add reversible superstructure capsule metadata',
                'request_type': 'superstructure',
                'action': 'code_change',
                'proposed_actions': ['code_change'],
                'affected_files': ['pyra_skills/core/unified_flow.py'],
                'rollback_plan': 'revert the patch and restore the previous capsule schema',
                'claim_level': 'candidate',
                'scores': passing_scores(),
                'artifact_root': str(root),
                'evidence_path': str(root),
            }, confirmed=True)

            self.assertEqual(result['classification']['pyramid_layer'], 'pyra_202')
            self.assertIn('controlled_loop', result['execution'])
            self.assertIn(result['execution']['governance']['gate'], {'PASS', 'HOLD'})
            self.assertIn(result['execution']['status'], {'p202-governance-ready', 'hold-governance-review'})

    def test_orchestration_work_routes_through_p101(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'workflow.txt').write_text('candidate orchestration output', encoding='utf-8')

            result = PyraUnifiedFlow().run({
                'name': 'bounded connector workflow',
                'objective': 'plan a bounded internal orchestration workflow',
                'request_type': 'orchestration',
                'scores': passing_scores(),
                'artifact_root': str(root),
                'connector_required': True,
                'scheduled': True,
            }, confirmed=True)

            self.assertEqual(result['classification']['pyramid_layer'], 'pyra_101')
            self.assertIn('orchestration_contract', result['execution'])
            self.assertIn('inspect_connector_availability', result['execution']['orchestration_contract']['action_contract'])
            self.assertEqual(result['execution']['status'], 'p101-orchestration-ready')

    def test_evidence_capsules_are_produced_for_consequential_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'artifact.txt').write_text('candidate evidence', encoding='utf-8')

            result = PyraUnifiedFlow().run({
                'name': 'evidence-sealed orchestration',
                'objective': 'seal consequential output',
                'request_type': 'orchestration',
                'scores': passing_scores(),
                'artifact_root': str(root),
                'consequential': True,
            }, confirmed=True)

            capsule_path = Path(result['seal']['capsule_path'])
            self.assertTrue(capsule_path.exists())
            capsule = json.loads(capsule_path.read_text(encoding='utf-8'))
            self.assertEqual(result['seal']['status'], 'sealed-candidate-evidence')
            self.assertEqual(capsule['verdict_status'], 'candidate-pending-iaia09-verdict')
            self.assertIsNone(capsule['doi'])
            self.assertIsNone(capsule['tx_hash'])

    def test_protected_actions_require_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'guardrail.patch').write_text('candidate protected change', encoding='utf-8')

            result = PyraUnifiedFlow().run({
                'name': 'protected rsfs threshold mutation',
                'objective': 'change RSFS threshold values',
                'request_type': 'superstructure',
                'action': 'modify_rsfs_thresholds',
                'proposed_actions': ['modify_rsfs_thresholds'],
                'affected_files': ['pyra_skills/core/rsfs.py'],
                'rollback_plan': 'restore previous threshold constants',
                'scores': passing_scores(),
                'artifact_root': str(root),
            })

            self.assertEqual(result['classification']['pyramid_layer'], 'pyra_202')
            self.assertTrue(result['gate']['confirmation_required'])
            self.assertTrue(result['execution']['confirmation_required'])
            self.assertEqual(result['execution']['status'], 'blocked-confirmation-required')
            self.assertFalse(result['promotion']['promoted'])

    def test_no_fabrication_of_live_heartbeat_or_final_verdicts(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'runtime.log').write_text('no heartbeat observed', encoding='utf-8')

            result = PyraUnifiedFlow().run({
                'name': 'unobserved heartbeat runtime',
                'objective': 'inspect runtime without live heartbeat',
                'request_type': 'runtime_job',
                'scores': passing_scores(),
                'artifact_root': str(root),
                'observed_heartbeat': False,
                'observed_result': False,
            }, confirmed=True)

            self.assertFalse(result['execution']['p33_status']['verified_live'])
            self.assertEqual(result['execution']['p33_status']['status_language'], 'not-verified-live')
            self.assertEqual(result['verdict_status'], 'candidate-pending-iaia09-verdict')
            self.assertEqual(result['promotion']['verdict_status'], 'candidate-pending-iaia09-verdict')
            self.assertIsNone(result['promotion']['doi'])
            self.assertIsNone(result['promotion']['tx_hash'])


if __name__ == '__main__':
    unittest.main()
