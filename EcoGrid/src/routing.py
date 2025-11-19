# src/routing.py
import heapq
from typing import Dict, Tuple, List, Optional, Callable
import math


def dijkstra(graph, source: str, target: str):
    """Dijkstra clássico que usa o peso calculado por `graph.neighbors()`.

    Retorna (path_list, cost) ou (None, inf) se não há caminho.
    """
    dist = {source: 0.0}
    prev: Dict[str, str] = {}
    pq = [(0.0, source)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == target:
            break
        if d > dist.get(u, float("inf")):
            continue
        for v, weight, cap in graph.neighbors(u):
            nd = d + weight
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    if target not in dist:
        return None, float("inf")
    # reconstruct
    path = []
    cur = target
    while cur != source:
        path.append(cur)
        cur = prev[cur]
    path.append(source)
    path.reverse()
    return path, dist[target]


def default_heuristic(graph, node: str, target: str) -> float:
    """Heurística simples para A*: tenta usar aresta direta (distância) quando existe;
    caso contrário retorna 0 (admissível).
    """
    # procurar vizinhos diretos do node para achar target e estimar perda mínima
    for neighbor, weight, cap in graph.neighbors(node):
        if neighbor == target:
            return weight
    return 0.0


def a_star(graph, source: str, target: str, heuristic_func: Optional[Callable] = None):
    """Algoritmo A* usando `heuristic_func(graph, node, target)`.

    Se `heuristic_func` for None, usa `default_heuristic`.
    """
    if heuristic_func is None:
        heuristic_func = lambda n, t: default_heuristic(graph, n, t)

    gscore: Dict[str, float] = {source: 0.0}
    fscore: Dict[str, float] = {source: heuristic_func(source, target)}
    prev: Dict[str, str] = {}
    open_set = [(fscore[source], source)]
    while open_set:
        _, current = heapq.heappop(open_set)
        if current == target:
            break
        for neighbor, weight, _cap in graph.neighbors(current):
            tentative_g = gscore[current] + weight
            if tentative_g < gscore.get(neighbor, float("inf")):
                prev[neighbor] = current
                gscore[neighbor] = tentative_g
                f = tentative_g + heuristic_func(neighbor, target)
                fscore[neighbor] = f
                heapq.heappush(open_set, (f, neighbor))
    if target not in gscore:
        return None, float("inf")
    path = []
    cur = target
    while cur != source:
        path.append(cur)
        cur = prev[cur]
    path.append(source)
    path.reverse()
    return path, gscore[target]
