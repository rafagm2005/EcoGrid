import json
from pprint import pprint

# Import Flask app and system from src.ui
# This uses the same in-memory 'system' instance as the server would.
from src.ui import app, system

print('Testing endpoints via Flask test_client')
with app.test_client() as c:
    print('\nGET /api/nodes')
    r = c.get('/api/nodes')
    print('status', r.status_code)
    try:
        data = r.get_json()
    except Exception:
        data = r.data.decode('utf-8')
    pprint(data)

    print('\nGET /api/forecast?node=C2&horizon=3600&steps=3')
    r = c.get('/api/forecast?node=C2&horizon=3600&steps=3')
    print('status', r.status_code)
    try:
        data = r.get_json()
    except Exception:
        data = r.data.decode('utf-8')
    pprint(data)

    print('\nPOST /api/simulate {node: C2, extra_load: 30}')
    r = c.post('/api/simulate', json={'node': 'C2', 'extra_load': 30})
    print('status', r.status_code)
    try:
        data = r.get_json()
    except Exception:
        data = r.data.decode('utf-8')
    pprint(data)

    print('\nPOST /api/balance')
    r = c.post('/api/balance')
    print('status', r.status_code)
    try:
        data = r.get_json()
    except Exception:
        data = r.data.decode('utf-8')
    pprint(data)

print('\nSystem transfers:', len(system.transfers))
print('Done')
