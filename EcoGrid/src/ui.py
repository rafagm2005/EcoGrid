from flask import Flask, jsonify, request, render_template_string, send_file
from .system import EcoGridSystem

app = Flask(__name__)

# single global system instance for local UI
system = EcoGridSystem()

# prepopulate some nodes if empty
if not system.graph.nodes:
    system.add_node("Sub1", capacity=1000, load=200)
    system.add_node("Sub2", capacity=800, load=300)
    system.add_node("C1", capacity=100, load=90)
    system.add_node("C2", capacity=120, load=110)
    system.add_node("C3", capacity=80, load=70)
    system.add_edge("Sub1","C1", distance_km=2.0, line_capacity=150)
    system.add_edge("Sub1","C2", distance_km=3.0, line_capacity=100)
    system.add_edge("Sub2","C3", distance_km=1.5, line_capacity=90)
    system.add_edge("Sub1","Sub2", distance_km=5.0, line_capacity=500)


INDEX_HTML = """
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>EcoGrid - Interface Local</title>
    <style>
      body{font-family:Segoe UI,Arial;margin:20px}
      table{border-collapse:collapse;width:720px}
      th,td{border:1px solid #ddd;padding:8px;text-align:left}
      th{background:#f4f4f4}
      .controls{margin-top:12px}
    </style>
  </head>
  <body>
    <h2>EcoGrid - Nós</h2>
    <div id="nodes"></div>
    <div class="controls">
      <h3>Simular Spike</h3>
      <form id="spikeForm" onsubmit="return submitSpike()">
        Node id: <input id="nid" value="C2" />
        Extra load: <input id="extra" value="30" type="number" />
        <button type="submit">Simular</button>
      </form>
      <button onclick="balance()">Rodar Balanceamento</button>
    </div>

    <div class="controls">
      <h3>Previsão de Carga (Forecast)</h3>
      Node: <select id="forecastNode"><option value="">--Todos--</option></select>
      Horizon(s): <input id="horizon" value="3600" type="number" style="width:80px" />
      Steps: <input id="steps" value="6" type="number" style="width:60px" />
      <button onclick="getForecast()">Obter Previsão</button>
      <button onclick="getForecastAll()">Previsão Todos</button>
    </div>

    <h3>Previsão</h3>
    <div id="forecast"></div>

    <h3>Log</h3>
    <pre id="log"></pre>

    <script>
      async function refresh(){
        const res = await fetch('/api/nodes');
        const data = await res.json();
        // popular tabela
        const rows = data.map(n=>`<tr><td>${n.id}</td><td>${n.tipo}</td><td>${n.load.toFixed(2)} ${n.unit}</td><td>${n.capacity.toFixed(2)} ${n.unit}</td><td>${(n.available).toFixed(2)} ${n.unit}</td></tr>`).join('')
        document.getElementById('nodes').innerHTML = `<table><tr><th>ID</th><th>Tipo</th><th>Load</th><th>Capacity</th><th>Available</th></tr>${rows}</table>`;
        // popular select de forecast
        const sel = document.getElementById('forecastNode');
        sel.innerHTML = '<option value="">--Todos--</option>' + data.map(n=>`<option value="${n.id}">${n.id}</option>`).join('');
      }

      async function renderForecastJson(obj){
        const container = document.getElementById('forecast');
        if(obj.error){
          container.innerHTML = `<pre>${JSON.stringify(obj,null,2)}</pre>`;
          return;
        }
        if(obj.node && obj.predictions){
          let html = `<h4>Forecast - ${obj.node}</h4>`;
          html += '<table><tr><th>Timestamp</th><th>Predição</th></tr>';
          obj.predictions.forEach(p=>{
            const d = new Date(p.ts*1000).toLocaleString();
            html += `<tr><td>${d}</td><td>${p.pred.toFixed(2)}</td></tr>`;
          });
          html += '</table>';
          container.innerHTML = html;
          return;
        }
        // caso seja um objeto com vários nós
        if(typeof obj === 'object'){
          let html = '';
          for(const k of Object.keys(obj)){
            const v = obj[k];
            if(v && v.predictions){
              html += `<h4>${k}</h4><table><tr><th>Timestamp</th><th>Predição</th></tr>`;
              v.predictions.forEach(p=>{
                const d = new Date(p.ts*1000).toLocaleString();
                html += `<tr><td>${d}</td><td>${p.pred.toFixed(2)}</td></tr>`;
              });
              html += '</table>';
            } else {
              html += `<pre>${JSON.stringify(v,null,2)}</pre>`;
            }
          }
          container.innerHTML = html;
        }
      }
      async function submitSpike(){
        const nid = document.getElementById('nid').value;
        const extra = Number(document.getElementById('extra').value);
        const res = await fetch('/api/simulate', {method:'POST',headers:{'Content-Type':'application/json'}, body: JSON.stringify({node: nid, extra_load: extra})});
        const data = await res.json();
        document.getElementById('log').textContent = JSON.stringify(data, null, 2);
        await refresh();
        return false;
      }
      async function balance(){
        const res = await fetch('/api/balance', {method:'POST'});
        const data = await res.json();
        document.getElementById('log').textContent = JSON.stringify(data, null, 2);
        await refresh();
      }
      async function getForecast(){
        const node = document.getElementById('forecastNode').value;
        const horizon = Number(document.getElementById('horizon').value || 3600);
        const steps = Number(document.getElementById('steps').value || 6);
        const qs = new URLSearchParams({node, horizon: String(horizon), steps: String(steps)});
        const res = await fetch('/api/forecast?' + qs.toString());
        const data = await res.json();
        await renderForecastJson(data);
      }

      async function getForecastAll(){
        const horizon = Number(document.getElementById('horizon').value || 3600);
        const steps = Number(document.getElementById('steps').value || 6);
        const qs = new URLSearchParams({horizon: String(horizon), steps: String(steps)});
        const res = await fetch('/api/forecast?' + qs.toString());
        const data = await res.json();
        await renderForecastJson(data);
      }
      refresh();
    </script>
  </body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(INDEX_HTML)


def infer_type(nid: str, node) -> str:
  # heurística: prefixo 'Sub' -> Subestação; prefixo 'C' -> Consumidor; caso contrário usar capacidade
  if isinstance(nid, str) and nid.lower().startswith('sub'):
    return 'Subestação'
  if isinstance(nid, str) and nid.lower().startswith('c'):
    return 'Consumidor'
  try:
    if node.capacity >= 500:
      return 'Subestação'
  except Exception:
    pass
  return 'Consumidor'


def node_to_dict(nid, node):
  return {
    "id": nid,
    "tipo": infer_type(nid, node),
    "capacity": node.capacity,
    "load": node.load,
    "available": node.available(),
    "unit": "kW"
  }


@app.route('/api/nodes')
def api_nodes():
  data = [node_to_dict(nid, node) for nid, node in system.graph.nodes.items()]
  return jsonify(data)


@app.route('/api/report', methods=['GET'])
def api_report():
  """Gera `nodes_report.json` no diretório do projeto e retorna o conteúdo."""
  import json, os
  data = [node_to_dict(nid, node) for nid, node in system.graph.nodes.items()]
  out_path = os.path.join(os.getcwd(), 'nodes_report.json')
  with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
  return send_file(out_path, mimetype='application/json', as_attachment=True)


@app.route('/api/simulate', methods=['POST'])
def api_simulate():
    body = request.get_json(force=True)
    nid = body.get('node')
    extra = float(body.get('extra_load', 0))
    ok = system.simulate_load_spike(nid, extra)
    # run balance immediately
    system.handle_events()
    data = {"ok": bool(ok), "nodes": [node_to_dict(nid, node) for nid, node in system.graph.nodes.items()]}
    return jsonify(data)


@app.route('/api/balance', methods=['POST'])
def api_balance():
    system.handle_events()
    return jsonify({"nodes": [node_to_dict(nid, node) for nid, node in system.graph.nodes.items()]})


@app.route('/api/logs')
def api_logs():
    """Consulta logs: /api/logs?node=C2&from=1620000000&to=1620003600"""
    node = request.args.get('node')
    try:
        ts_from = int(request.args.get('from', '0'))
        ts_to = int(request.args.get('to', str(2**31-1)))
    except ValueError:
        return jsonify({"error": "invalid timestamps"}), 400
    if not node:
        return jsonify({"error": "missing node parameter"}), 400
    items = system.history.range_for_node(node, ts_from, ts_to)
    # retornar como lista de {key, ts, val}
    out = []
    for k, v in items:
        out.append({"key": k, "ts": v.get('ts'), "node": v.get('node'), "val": v.get('val')})
    return jsonify(out)


@app.route('/api/transfers')
def api_transfers():
    """Retorna histórico de transferências realizadas pelo sistema."""
    return jsonify(system.transfers)


@app.route('/api/forecast')
def api_forecast():
  """Endpoint para previsões.

  Query params:
    node=ID (opcional) - se presente, retorna forecast para esse nó; se ausente, retorna para todos
    horizon - segundos (opcional)
    steps - número de passos previstos (opcional)
  """
  node = request.args.get('node')
  try:
    horizon = int(request.args.get('horizon', '3600'))
    steps = int(request.args.get('steps', '6'))
  except ValueError:
    return jsonify({"error": "invalid params"}), 400
  if node:
    out = system.generate_forecast_for_node(node, horizon, steps)
    return jsonify(out)
  out = system.generate_forecast_all(horizon, steps)
  return jsonify(out)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
