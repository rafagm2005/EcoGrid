# main.py
from src.system import EcoGridSystem

import time

def demo():
    sys = EcoGridSystem()
    # criar nós
    sys.add_node("Sub1", capacity=1000, load=200)
    sys.add_node("Sub2", capacity=800, load=300)
    sys.add_node("C1", capacity=100, load=90)
    sys.add_node("C2", capacity=120, load=110)
    sys.add_node("C3", capacity=80, load=70)
    # criar arestas
    sys.add_edge("Sub1","C1", distance_km=2.0, line_capacity=150)
    sys.add_edge("Sub1","C2", distance_km=3.0, line_capacity=100)
    sys.add_edge("Sub2","C3", distance_km=1.5, line_capacity=90)
    sys.add_edge("Sub1","Sub2", distance_km=5.0, line_capacity=500)

    # log leituras iniciais
    ts = int(time.time())
    for nid in sys.graph.nodes:
        sys.log_reading(nid, ts, sys.graph.get_node(nid).load)

    # simular spike em C2
    print("Antes do spike:", sys.graph.get_node("C2").load)
    sys.simulate_load_spike("C2", extra_load=30)  # causa sobrecarga: 110 + 30 > 120
    sys.handle_events()
    print("Depois do balanceamento:")
    for nid in sys.graph.nodes:
        node = sys.graph.get_node(nid)
        print(f"{nid}: load={node.load:.2f} / capacity={node.capacity:.2f}")

if __name__ == "__main__":
    demo()
