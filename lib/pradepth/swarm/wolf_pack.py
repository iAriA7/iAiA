from __future__ import annotations
import hashlib, time
from dataclasses import dataclass, field
from typing import Any
PHI = 0.77
@dataclass
class WolfNode:
    node_id: int; rank: str; name: str; alive: bool = True; truth_hash: str = ''; tasks_completed: int = 0; observations: list = field(default_factory=list)
class WolfPackSwarm:
    def __init__(self, pack_size=18):
        self.nodes = []; self._build_pack(pack_size); self._truth = {}; self._truth_seal = ''
    def _build_pack(self, size):
        self.nodes.append(WolfNode(0, 'alpha', 'Alpha-Prime'))
        bc = min(3, size-1)
        for i in range(bc): self.nodes.append(WolfNode(i+1, 'beta', f'Beta-{i}'))
        dc = min(6, size-1-bc)
        for i in range(dc): self.nodes.append(WolfNode(i+1+bc, 'delta', f'Delta-{i}'))
        os_ = 1+bc+dc
        for i in range(size-os_): self.nodes.append(WolfNode(os_+i, 'omega', f'Omega-{i}'))
    def set_truth(self, key, value):
        alpha = self._get_alpha()
        if not alpha or not alpha.alive: return {'success': False, 'reason': 'NO_ALPHA'}
        self._truth[key] = value; self._truth_seal = self._seal_truth()
        replicated = 0
        for n in self.nodes:
            if n.rank == 'beta' and n.alive: n.truth_hash = self._truth_seal; replicated += 1
        return {'success': True, 'key': key, 'truth_seal': self._truth_seal[:32], 'replicated_to': replicated, 'alpha': alpha.name}
    def get_truth(self, key=None):
        if key: return {'key': key, 'value': self._truth.get(key), 'seal': self._truth_seal[:32]}
        return {'truth': self._truth, 'seal': self._truth_seal[:32]}
    def alpha_failover(self):
        alpha = self._get_alpha()
        if alpha and alpha.alive: return {'failover': False, 'reason': 'ALPHA_ALIVE'}
        betas = [n for n in self.nodes if n.rank == 'beta' and n.alive]
        if not betas: return {'failover': False, 'reason': 'NO_BETA'}
        new_alpha = betas[0]; new_alpha.rank = 'alpha'
        integrity = 'VERIFIED' if new_alpha.truth_hash == self._truth_seal else 'DEGRADED'
        return {'failover': True, 'new_alpha': new_alpha.name, 'integrity': integrity, 'truth_seal': self._truth_seal[:32]}
    def assign_task(self, task):
        executors = [n for n in self.nodes if n.rank in ('delta','omega') and n.alive]
        if not executors: executors = [n for n in self.nodes if n.alive]
        target = executors[int(len(executors)*PHI) % len(executors)]; target.tasks_completed += 1
        return {'assigned_to': target.name, 'rank': target.rank, 'task_seal': hashlib.sha3_256(str(task).encode()).hexdigest()[:16]}
    def status(self):
        ranks = {}
        for n in self.nodes:
            if n.rank not in ranks: ranks[n.rank] = {'total': 0, 'alive': 0}
            ranks[n.rank]['total'] += 1
            if n.alive: ranks[n.rank]['alive'] += 1
        alpha = self._get_alpha()
        return {'algorithm': 'wolf_pack_swarm', 'total_nodes': len(self.nodes), 'alive_nodes': sum(1 for n in self.nodes if n.alive), 'alpha': alpha.name if alpha else 'NONE', 'alpha_alive': alpha.alive if alpha else False, 'truth_seal': self._truth_seal[:32] if self._truth_seal else 'NONE', 'ranks': ranks, 'single_source_of_truth': True}
    def _get_alpha(self): return next((n for n in self.nodes if n.rank == 'alpha'), None)
    def _seal_truth(self): return hashlib.sha3_512((str(self._truth) + str(time.time())).encode()).hexdigest()
