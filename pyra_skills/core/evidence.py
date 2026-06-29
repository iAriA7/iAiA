"""Deterministic candidate evidence capsules for pyra_skills."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, Iterable
from datetime import datetime, timezone
import hashlib
import json
import uuid

HASH_ALGORITHMS = ('sha256', 'sha512', 'sha3_256', 'sha3_512')


@dataclass
class EvidenceCapsuleBuilder:
    stage_gate: str = 'POC'
    verdict_status: str = 'candidate-pending-iaia09-verdict'

    def build_for_path(self, path: str | Path, artifact_name: str | None = None) -> Dict[str, Any]:
        root = Path(path)
        if not root.exists():
            raise FileNotFoundError(str(root))
        files = list(self._iter_files(root))
        file_hashes = {str(p.relative_to(root) if root.is_dir() else p.name): self._hash_file(p) for p in files}
        canonical = json.dumps(file_hashes, sort_keys=True, ensure_ascii=False).encode('utf-8')
        capsule = {
            'capsule_id': str(uuid.uuid4())[:12],
            'created_at': datetime.now(timezone.utc).isoformat(),
            'artifact_name': artifact_name or root.name,
            'artifact_boundary': str(root),
            'stage_gate': self.stage_gate,
            'verdict_status': self.verdict_status,
            'doi': None,
            'tx_hash': None,
            'non_finality_notice': 'Candidate evidence only; no DOI, chain anchor, or final verdict is implied.',
            'file_count': len(files),
            'file_hashes': file_hashes,
            'hash_layers': self._hash_bytes(canonical),
        }
        return capsule

    def write_capsule(self, path: str | Path, output: str | Path | None = None, artifact_name: str | None = None) -> Path:
        capsule = self.build_for_path(path, artifact_name=artifact_name)
        out = Path(output) if output else Path(path) / 'PYRA_EVIDENCE_CAPSULE.json'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(capsule, indent=2, sort_keys=True), encoding='utf-8')
        return out

    def verify_capsule(self, path: str | Path, capsule_path: str | Path) -> Dict[str, Any]:
        current = self.build_for_path(path)
        recorded = json.loads(Path(capsule_path).read_text(encoding='utf-8'))
        ok = current['file_hashes'] == recorded.get('file_hashes', {})
        return {'verified': ok, 'current_file_count': current['file_count'], 'recorded_file_count': recorded.get('file_count')}

    @staticmethod
    def _iter_files(root: Path) -> Iterable[Path]:
        if root.is_file():
            yield root
            return
        excluded_names = {'PYRA_EVIDENCE_CAPSULE.json', 'SEAL.json'}
        excluded_suffixes = {'.pyc', '.pyo'}
        excluded_parts = {'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache'}
        for p in sorted(root.rglob('*')):
            if not p.is_file():
                continue
            if p.name in excluded_names or p.suffix in excluded_suffixes:
                continue
            if any(part in excluded_parts for part in p.parts):
                continue
            yield p

    @staticmethod
    def _hash_file(path: Path) -> Dict[str, str]:
        data = path.read_bytes()
        return EvidenceCapsuleBuilder._hash_bytes(data)

    @staticmethod
    def _hash_bytes(data: bytes) -> Dict[str, str]:
        return {
            'sha256': hashlib.sha256(data).hexdigest(),
            'sha512': hashlib.sha512(data).hexdigest(),
            'sha3_256': hashlib.sha3_256(data).hexdigest(),
            'sha3_512': hashlib.sha3_512(data).hexdigest(),
        }
