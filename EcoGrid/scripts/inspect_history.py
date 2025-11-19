from src.ui import system
import time
node = list(system.graph.nodes.keys())[0]
print('node=',node)
start = int(time.time())-3600
for i in range(6):
    ts = start + i*60
    system.log_reading(node, ts, 80.0 + i*40.0)
items = system.history.range_for_node(node, start, int(time.time()))
print('found items:', len(items))
for k,v in items:
    print(k, v)
print('generate_forecast:', system.generate_forecast_for_node(node, 3600, 3))
