# src/system.py
from .graph import EnergyGraph
from .avl import AVLTree
from .bplus import BPlus
from .routing import dijkstra, a_star
from .events import EventQueue, Event
from .forecast import Forecaster
import random
import time

class EcoGridSystem:
    def __init__(self, persist_path="bplus_store.json"):
        self.graph = EnergyGraph()
        self.registry = AVLTree()   # metadata: node_id -> node info
        self.history = BPlus(persist_path)
        self.events = EventQueue()
        self.forecaster = Forecaster()
        self.transfers = []  # registro de transferências realizadas

    def add_node(self, node_id, capacity, load=0.0):
        self.graph.add_node(node_id, capacity, load)
        self.registry.insert(node_id, {"capacity": capacity, "load": load})

    def add_edge(self, a, b, distance_km, line_capacity):
        self.graph.add_edge(a,b,distance_km,line_capacity)

    def log_reading(self, node_id, timestamp, value):
        # save in B+ with composite key (timestamp,node_id)
        key = f"{timestamp:020d}_{node_id}"
        self.history.insert(key, {"node": node_id, "ts": timestamp, "val": value})

    def simulate_load_spike(self, node_id, extra_load):
        node = self.graph.get_node(node_id)
        if not node:
            return False
        node.load += extra_load
        self.registry.insert(node_id, {"capacity": node.capacity, "load": node.load})
        # push event with high priority
        # priority: quanto maior a sobrecarga, maior prioridade (menor valor aqui é mais prioritário)
        overload = max(0.0, node.load - node.capacity)
        prio = 0 if overload > 0 else 5
        ev = Event(priority=prio, time=time.time(), type="spike", payload={"node": node_id})
        self.events.push(ev)
        return True

    def handle_events(self):
        # processar eventos até esvaziar: eventos com menor `priority` saem primeiro (EventQueue usa heap)
        while not self.events.is_empty():
            ev = self.events.pop()
            if ev is None:
                break
            if ev.type == "spike":
                nid = ev.payload.get("node")
                node = self.graph.get_node(nid)
                if not node:
                    continue
                # avaliar overload
                while node.load > node.capacity:
                    overload = node.load - node.capacity
                    if overload <= 0:
                        break
                    # achar candidatos via registry (AVL inorder) para usar busca O(log n) por chave
                    candidates = []
                    for tid, meta in self.registry.inorder():
                        if tid == nid:
                            continue
                        tgt_node = self.graph.get_node(tid)
                        if not tgt_node:
                            continue
                        avail = tgt_node.available()
                        if avail <= 0:
                            continue
                        # usar A* para estimar caminho e custo
                        path_cost = None
                        path = None
                        try:
                            path, cost = a_star(self.graph, nid, tid)
                            path_cost = cost
                        except Exception:
                            path = None
                            path_cost = float('inf')
                        if path is None:
                            continue
                        # calcular gargalo da linha (min line_capacity ao longo do caminho)
                        bottleneck = float('inf')
                        # percorrer pares consecutivos no caminho
                        for i in range(len(path)-1):
                            a = path[i]
                            b = path[i+1]
                            # procurar aresta em adj
                            for nb, dist_km, cap in self.graph.adj.get(a, []):
                                if nb == b:
                                    bottleneck = min(bottleneck, cap)
                                    break
                        if bottleneck <= 0:
                            continue
                        candidates.append((tid, tgt_node, avail, path, path_cost, bottleneck))
                    if not candidates:
                        # não há destinos disponíveis; sair do loop
                        break
                    # ordenar candidatos por custo do caminho (menor perda primeiro)
                    candidates.sort(key=lambda x: x[4])
                    transferred_any = False
                    for tid, tgt_node, avail, path, cost, bottleneck in candidates:
                        if overload <= 0:
                            break
                        # quanto podemos transferir por esta rota?
                        max_transfer = min(avail, overload, bottleneck)
                        if max_transfer <= 0:
                            continue
                        # aplicar transferência
                        node.load -= max_transfer
                        tgt_node.load += max_transfer
                        overload -= max_transfer
                        transferred_any = True
                        ts = int(time.time())
                        # registrar leituras e transferência
                        self.log_reading(nid, ts, node.load)
                        self.log_reading(tid, ts, tgt_node.load)
                        self.transfers.append({
                            "ts": ts,
                            "from": nid,
                            "to": tid,
                            "amount": max_transfer,
                            "path": path,
                            "cost": cost,
                        })
                        # atualizar registry meta
                        self.registry.insert(nid, {"capacity": node.capacity, "load": node.load})
                        self.registry.insert(tid, {"capacity": tgt_node.capacity, "load": tgt_node.load})
                    if not transferred_any:
                        # não foi possível transferir para os candidatos (capacidade insuficiente)
                        break
            # additional event types can be added

    def benchmark(self, nodes_count=1000):
        import time
        # random graph generation small-scale for benchmark
        for i in range(nodes_count):
            self.add_node(f"N{i}", capacity=random.uniform(50,200), load=random.uniform(0,50))
        # random edges
        import itertools, random
        keys = list(self.graph.nodes.keys())
        for _ in range(nodes_count*2):
            a,b = random.sample(keys,2)
            self.add_edge(a,b, distance_km=random.uniform(0.5,10.0), line_capacity=random.uniform(50,500))
        t0 = time.time()
        # sample path finding
        for _ in range(200):
            a,b = random.sample(keys,2)
            p,c = dijkstra(self.graph, a, b)
        t1 = time.time()
        return {"time": t1-t0}

    def generate_forecast_for_node(self, node_id: str, horizon_seconds: int = 3600, steps: int = 6):
        """Gera previsões de carga para `node_id` usando histórico da B+.

        - horizon_seconds: janela total para previsão (por ex. 3600 = 1 hora)
        - steps: número de pontos previstos (equidistantes)
        Retorna dict com timestamps previstos e valores.
        """
        # coletar histórico disponível (usar janela histórica razoável)
        now = int(time.time())
        window_start = now - 24*3600  # usar últimas 24h como padrão para treino
        items = self.history.range_for_node(node_id, window_start, now)
        if not items:
            return {"node": node_id, "error": "no history"}
        # extrair timestamps e vals
        ts = []
        vals = []
        for k, v in items:
            ts.append(v.get('ts'))
            vals.append(v.get('val'))
        import numpy as np
        timestamps = np.array(ts, dtype=float)
        loads = np.array(vals, dtype=float)
        # treinar forecaster
        try:
            self.forecaster.fit(timestamps, loads)
        except Exception:
            pass
        # gerar timestamps futuros
        future_ts = np.linspace(now+1, now + horizon_seconds, steps)
        preds = self.forecaster.predict(future_ts)
        # montar resultado
        out = {"node": node_id, "predictions": []}
        for t, p in zip(future_ts, preds.tolist()):
            out["predictions"].append({"ts": int(t), "pred": float(p)})
        # salvar JSON simples
        import json, os
        path = os.path.join(os.getcwd(), f'forecast_{node_id}.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(out, f, indent=2)
        return out

    def generate_forecast_all(self, horizon_seconds: int = 3600, steps: int = 6):
        res = {}
        for nid, _ in self.graph.nodes.items():
            res[nid] = self.generate_forecast_for_node(nid, horizon_seconds, steps)
        # salvar arquivo agregado
        import json, os
        path = os.path.join(os.getcwd(), 'forecast_all.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(res, f, indent=2)
        return res

    def schedule_preventative_checks(self, horizon_seconds: int = 3600, steps: int = 6, margin: float = 0.95):
        """Gera eventos preventivos quando a previsão excede `capacity * margin`.

        - horizon_seconds: janela de previsão em segundos
        - steps: número de passos previstos
        - margin: fração da capacidade que dispara um evento (ex.: 0.95 = 95% da capacidade)

        Retorna número de eventos agendados.
        """
        scheduled = 0
        now = int(time.time())
        for nid, node in list(self.graph.nodes.items()):
            try:
                out = self.generate_forecast_for_node(nid, horizon_seconds, steps)
            except Exception:
                continue
            if not out or 'predictions' not in out:
                continue
            # require a minimum number of recent historical samples before acting
            recent_window = 3600  # only consider last hour for preventative checks
            items = self.history.range_for_node(nid, now - recent_window, now)
            if len(items) < 3:
                continue
            # ensure the latest sample is recent
            try:
                last_ts = items[-1][1].get('ts', 0)
                if last_ts < now - recent_window:
                    continue
            except Exception:
                continue
            cap = getattr(node, 'capacity', None)
            if cap is None:
                continue
            for p in out['predictions']:
                pred = float(p.get('pred', 0.0))
                ts = int(p.get('ts', now))
                if pred >= cap * margin:
                    ev = Event(level=1, time=time.time(), type='preventative', payload={'node': nid, 'predicted': pred, 'ts': ts})
                    self.events.push(ev)
                    scheduled += 1
                    # uma vez agendado para este nó, podemos pular as previsões futuras
                    break
        return scheduled
