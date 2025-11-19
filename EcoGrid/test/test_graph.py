# tests/test_graph.py
from src.graph import EnergyGraph
from src.routing import dijkstra

def test_graph_shortest_path():
    g = EnergyGraph()
    g.add_node("A", 100, 10)
    g.add_node("B", 100, 20)
    g.add_node("C", 100, 5)
    g.add_edge("A","B",1.0,100)
    g.add_edge("B","C",1.0,100)
    g.add_edge("A","C",3.0,100)
    path, cost = dijkstra(g,"A","C")
    assert path in (["A","B","C"], ["A","C"])
    assert cost >= 0
# tests/test_graph.py
from src.graph import EnergyGraph
from src.routing import dijkstra

def test_graph_shortest_path():
    g = EnergyGraph()
    g.add_node("A", 100, 10)
    g.add_node("B", 100, 20)
    g.add_node("C", 100, 5)
    g.add_edge("A","B",1.0,100)
    g.add_edge("B","C",1.0,100)
    g.add_edge("A","C",3.0,100)
    path, cost = dijkstra(g,"A","C")
    assert path in (["A","B","C"], ["A","C"])
    assert cost >= 0
