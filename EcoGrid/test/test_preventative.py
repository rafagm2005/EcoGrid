import time
from src.ui import app, system


def seed_rising_history(node_id, points=6, start_ts=None):
    if start_ts is None:
        start_ts = int(time.time()) - 3600
    for i in range(points):
        ts = start_ts + i * 60
        val = 80.0 + i * 40.0  # aumento acentuado para forçar previsão acima da capacidade
        system.log_reading(node_id, ts, val)


def test_schedule_preventative_events():
    # escolher um nó com baixa capacidade
    nid = None
    for k, v in system.graph.nodes.items():
        nid = k
        break
    assert nid is not None
    # garantir que a capacidade seja pequena para o teste
    node = system.graph.get_node(nid)
    node.capacity = 100.0
    node.load = 50.0
    system.registry.insert(nid, {'capacity': node.capacity, 'load': node.load})
    # sem histórico não deve agendar
    # limpar eventos
    while not system.events.is_empty():
        system.events.pop()
    # garantir que não existam entradas históricas recentes para este nó (tests isolados)
    try:
        new_pages = []
        for page in system.history.pages:
            new_page = [(k,v) for k,v in page if not k.endswith(f"_{nid}")]
            if new_page:
                new_pages.append(new_page)
        if not new_pages:
            new_pages = [[]]
        system.history.pages = new_pages
        system.history._rebuild_index()
        system.history._flush()
    except Exception:
        pass
    scheduled_before = system.schedule_preventative_checks(horizon_seconds=3600, steps=3, margin=0.9)
    # sem histórico, não agenda
    assert scheduled_before == 0
    # inserir histórico crescente
    seed_rising_history(nid, points=6)
    scheduled = system.schedule_preventative_checks(horizon_seconds=3600, steps=3, margin=0.9)
    assert scheduled >= 1
    # verificar que há eventos na fila
    assert len(system.events) >= 1
    # processar eventos (handle_events deverá tentar balancear)
    system.handle_events()
    # transfers pode ser vazio dependendo de rotas, mas eventos consumidos
    assert system.events.is_empty()
