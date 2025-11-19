import time
import json
from src.ui import app, system


def seed_history_for_node(node_id, points=6, start_ts=None):
    if start_ts is None:
        start_ts = int(time.time()) - 3600
    for i in range(points):
        ts = start_ts + i * 60
        val = 50.0 + i * 2.0
        system.log_reading(node_id, ts, val)


def test_api_forecast_single_node():
    # garantir histórico para C2
    seed_history_for_node('C2', points=8)
    client = app.test_client()
    resp = client.get('/api/forecast?node=C2&horizon=3600&steps=4')
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data, dict)
    assert data.get('node') == 'C2'
    preds = data.get('predictions')
    assert isinstance(preds, list)
    assert len(preds) == 4
    for p in preds:
        assert 'ts' in p and 'pred' in p


def test_api_forecast_all_nodes():
    # garantir histórico para todos os nós existentes
    for nid in list(system.graph.nodes.keys()):
        seed_history_for_node(nid, points=5)
    client = app.test_client()
    resp = client.get('/api/forecast?horizon=1800&steps=2')
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data, dict)
    # deve conter chaves para vários nós
    assert len(data) >= 1
    # checar formato do primeiro nó com previsões
    for k, v in data.items():
        assert isinstance(v, dict)
        if 'predictions' in v and isinstance(v['predictions'], list):
            assert len(v['predictions']) == 2
            break
