import time
from src.scheduler import run_once
from src.ui import system


def seed_history(node_id, points=6):
    start = int(time.time()) - 600
    for i in range(points):
        ts = start + i * 60
        system.log_reading(node_id, ts, 80.0 + i * 40.0)


def test_run_once_schedules_events():
    # pick a node
    nid = list(system.graph.nodes.keys())[0]
    node = system.graph.get_node(nid)
    # set small capacity
    node.capacity = 100.0
    node.load = 50.0
    system.registry.insert(nid, {'capacity': node.capacity, 'load': node.load})
    # clear events and history for determinism
    while not system.events.is_empty():
        system.events.pop()
    # remove existing history entries for this node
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
    # seed rising history then run once
        seed_history(nid, points=6)
        scheduled = run_once(system, horizon_seconds=3600, steps=3, margin=0.9, handle_events=False, log_path='test_scheduler.log')
        assert scheduled >= 1
        assert len(system.events) >= 1
*** End Patch