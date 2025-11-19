import time
try:
    import sys, os
    # ensure workspace root is on sys.path
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)
    from src.ui import system
except Exception as e:
    import traceback
    print('Import error:', e)
    traceback.print_exc()
    raise

nid = list(system.graph.nodes.keys())[0]
print('Using node:', nid)

# ensure small capacity
node = system.graph.get_node(nid)
node.capacity = 100.0
node.load = 50.0
system.registry.insert(nid, {'capacity': node.capacity, 'load': node.load})

# clear events
while not system.events.is_empty():
    system.events.pop()

print('Schedule before seeding:', system.schedule_preventative_checks(horizon_seconds=3600, steps=3, margin=0.9))

# seed rising history
start = int(time.time()) - 3600
for i in range(6):
    ts = start + i*60
    val = 80.0 + i * 40.0
    system.log_reading(nid, ts, val)
    print('seeded', ts, val)

print('Entries in history:', len(system.history.range_for_node(nid, start, int(time.time()))))

out = system.generate_forecast_for_node(nid, horizon_seconds=3600, steps=3)
print('Forecast output:', out)

scheduled = system.schedule_preventative_checks(horizon_seconds=3600, steps=3, margin=0.9)
print('Scheduled events:', scheduled)
print('Events in queue:', len(system.events))

# print queued events
while not system.events.is_empty():
    ev = system.events.pop()
    print('Event:', ev)

# run handle_events to see effect
system.handle_events()
print('Transfers logged:', len(system.transfers))
print('Done')
