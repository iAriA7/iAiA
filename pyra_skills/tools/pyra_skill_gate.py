#!/usr/bin/env python3
"""Small CLI for local QEDO/RSFS checks without external side effects."""

import argparse
import json
from pyra_skills.core import QEDOEngine, RSFSGate


def main():
    parser = argparse.ArgumentParser(description='Run local pyra_skills QEDO/RSFS gates.')
    parser.add_argument('--artifact', required=True)
    parser.add_argument('--request-type', default='code_change')
    parser.add_argument('--correctness', type=float, default=0.0)
    parser.add_argument('--evidence-quality', type=float, default=0.0)
    parser.add_argument('--security-posture', type=float, default=0.0)
    parser.add_argument('--compliance-gate', type=float, default=0.0)
    args = parser.parse_args()

    scores = {
        'correctness': args.correctness,
        'alignment': args.correctness,
        'stability': args.correctness,
        'ui_integrity': args.correctness,
        'deploy_readiness': args.correctness,
        'evidence_quality': args.evidence_quality,
        'security_posture': args.security_posture,
        'compliance_gate': args.compliance_gate,
    }
    rsfs = RSFSGate().evaluate(scores, context=args.artifact)
    qedo = QEDOEngine().decide(
        artifact=args.artifact,
        request_type=args.request_type,
        scores={'quality': args.correctness, 'evidence': args.evidence_quality, 'delta_risk': 0.4},
        evidence_present=args.evidence_quality >= 0.85,
    )
    print(json.dumps({'rsfs': rsfs.to_dict(), 'qedo': qedo.to_dict()}, indent=2))


if __name__ == '__main__':
    main()
