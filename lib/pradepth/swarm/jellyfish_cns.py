from __future__ import annotations
import hashlib, math, time
from dataclasses import dataclass, field
from typing import Any
PHI = 0.77; RING_SIZES = [3, 6, 9, 18, 41]
@dataclass
class NerveNode:
    node_id: int; ring: int; position: float; alive: bool = True; pulse_count: int = 0; last_pulse: float = 0.0; connections: list = field(default_factory=list)
    @property
    def propagation_delay(self): return PHI ** (4 - self.ring) * 0.001
class JellyfishCNS:
    def __init__(self, node_count=77):
        self.nodes = []; self._build_rings(node_count); self._connect_rings()
    def _build_rings(self, total):
        nid = 0; ri = 0; rem = total
        for rs in RING_SIZES:
            actual = min(rs, rem)
            for i in range(actual):
                self.nodes.append(NerveNode(node_id=nid, ring=ri, position=2*math.pi*i/actual)); nid += 1; rem -= 1
            ri += 1
            if rem <= 0: break
    def _connect_rings(self):
        for node in self.nodes:
            same = sorted([n for n in self.nodes if n.ring == node.ring and n.node_id != node.node_id], key=lambda n: abs(n.position - node.position))
            node.connections.extend(n.node_id for n in same[:2])
            for delta in [-1, 1]:
                adj = sorted([n for n in self.nodes if n.ring == node.ring + delta], key=lambda n: abs(n.position - node.position))
                if adj: node.connections.append(adj[0].node_id)
    def pulse(self, origin_id, signal):
        origin = self.nodes[origin_id] if origin_id < len(self.nodes) else self.nodes[0]
        visited = set(); trace = []; queue = [(origin.node_id, 0)]
        while queue:
            nid, hops = queue.pop(0)
            if nid in visited: continue
            visited.add(nid); node = self.nodes[nid]; node.pulse_count += 1; node.last_pulse = time.time()
            trace.append({'node': nid, 'ring': node.ring, 'hops': hops})
            for conn in node.connections:
                if conn not in visited and self.nodes[conn].alive: queue.append((conn, hops + 1))
        return {'origin': origin_id, 'signal': signal, 'signal_hash': hashlib.sha3_256(signal.encode()).hexdigest()[:16], 'nodes_reached': len(visited), 'total_nodes': len(self.nodes), 'max_hops': max(t['hops'] for t in trace) if trace else 0, 'propagation_trace': trace[:10], 'coverage': round(len(visited)/len(self.nodes)*100, 1)}
    def heal(self, dead_node_id):
        if dead_node_id >= len(self.nodes): return {'healed': False}
        dead = self.nodes[dead_node_id]; dead.alive = False; rerouted = 0
        for cid in dead.connections:
            cn = self.nodes[cid]
            for oid in dead.connections:
                if oid != cid and oid not in cn.connections: cn.connections.append(oid); rerouted += 1
        return {'healed': True, 'dead_node': dead_node_id, 'ring': dead.ring, 'rerouted': rerouted, 'alive': sum(1 for n in self.nodes if n.alive)}
    def status(self):
        rings = {}
        for n in self.nodes:
            r = f'ring_{n.ring}'
            if r not in rings: rings[r] = {'total': 0, 'alive': 0}
            rings[r]['total'] += 1
            if n.alive: rings[r]['alive'] += 1
        return {'algorithm': 'jellyfish_cns', 'total_nodes': len(self.nodes), 'alive_nodes': sum(1 for n in self.nodes if n.alive), 'rings': rings, 'single_point_of_failure': False, 'topology': 'radial_nerve_net'}
