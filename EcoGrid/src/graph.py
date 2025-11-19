# src/graph.py
from typing import Tuple, List, Any, Dict
from .avl import AVLTree


class EnergyNode:
    def __init__(self, node_id: str, capacity: float, load: float = 0.0):
        self.id = node_id
        self.capacity = capacity
        self.load = load  # current consumption

    def available(self):
        return self.capacity - self.load


class EnergyGraph:
    """Grafo de energia: armazena adjacência em dict e nós em uma AVLTree.

    Nota: a property `nodes` retorna um *snapshot* dict com os nós atuais
    para manter compatibilidade com código que espera um mapeamento.
    Consultas individuais usam O(log n) via AVL.
    """
    def __init__(self):
        # adjacency: node_id -> list of (neighbor_id, weight, capacity)
        self._nodes = AVLTree()
        self.adj: Dict[str, List[Tuple[str, float, float]]] = {}

    def add_node(self, node_id: str, capacity: float, load: float = 0.0):
        node = EnergyNode(node_id, capacity, load)
        self._nodes.insert(node_id, node)
        self.adj.setdefault(node_id, [])

    def add_edge(self, a: str, b: str, distance_km: float, line_capacity: float):
        # store edge parameters; weight will be computed dynamically by neighbors()
        self.adj.setdefault(a, []).append((b, distance_km, line_capacity))
        self.adj.setdefault(b, []).append((a, distance_km, line_capacity))

    def get_node(self, node_id: str):
        return self._nodes.get(node_id)

    @property
    def nodes(self):
        # retorna snapshot dict {id: EnergyNode}
        return {k: v for k, v in self._nodes.inorder()}

    def neighbors(self, node_id: str):
        # return tuples (neighbor_id, computed_weight, line_capacity)
        res = []
        for item in self.adj.get(node_id, []):
            # stored as (neighbor, distance_km, line_capacity)
            neighbor, distance_km, line_capacity = item
            loss = distance_km * 0.01
            weight = loss + (1.0 / (line_capacity + 1e-6))
            res.append((neighbor, weight, line_capacity))
        return res
