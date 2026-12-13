"""Interface web local do LLM Detective.

Abre uma pagina no navegador onde podes:
  - escolher um caso do MuSR, dar o teu palpite e ver o que cada modelo e estrategia respondem;
  - colar o teu proprio misterio (por exemplo, um texto da net) e ver o modelo a resolve-lo;
  - inverter a ordem dos suspeitos para testar o viés de posicao.

Corre so no teu computador (127.0.0.1) e so aceita modelos LOCAIS (base_url localhost).

Uso:
  python app.py                       # usa models.json e data/musr_sample.jsonl
  python app.py --mock                # sem modelos: so para testar a interface
  python app.py --cases outro.jsonl --port 5055
"""
import argparse
import json
import os
import threading
import time
import webbrowser
from urllib.parse import urlparse

from flask import Flask, Response, jsonify, request

from data import load_jsonl
from llm import LLM
from prompts import SYSTEM, STRATEGIES, build_prompt
from run_experiments import parse_answer

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1_000_000
STATE = {"cases": [], "models": {}}
_llms = {}
_lock = threading.Lock()  # um pedido de cada vez ao modelo local


def is_local(base_url):
    host = urlparse(base_url or "").hostname or ""
    return host in ("localhost", "127.0.0.1", "::1")


def load_models(path, mock):
    models = {}
    if mock:
        models["mock"] = {"name": "mock"}
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for m in json.load(f):
                if is_local(m.get("base_url")):  # ignora tudo o que nao seja local
                    models[m["name"]] = m
    return models


def load_cases(path):
    for p in ([path] if path else ["data/musr_sample.jsonl", "sample_cases.jsonl"]):
        if p and os.path.exists(p):
            return load_jsonl(p)
    return []


def get_llm(name):
    if name not in _llms:
        m = STATE["models"][name]
        _llms[name] = LLM(m["name"], base_url=m.get("base_url"),
                          api_key=m.get("api_key", "ollama"))
    return _llms[name]


@app.get("/")
def index():
    return Response(PAGE, mimetype="text/html")


@app.get("/api/info")
def info():
    return jsonify({
        "models": list(STATE["models"]),
        "cases": [{"i": i, "id": c["id"]} for i, c in enumerate(STATE["cases"])],
    })


@app.get("/api/case/<int:i>")
def case(i):
    if not 0 <= i < len(STATE["cases"]):
        return jsonify({"error": "caso inexistente"}), 404
    c = STATE["cases"][i]
    # a resposta certa NAO e enviada ao navegador (fica no servidor)
    return jsonify({"id": c["id"], "story": c["story"], "question": c["question"],
                    "choices": c["choices"]})


@app.post("/api/solve")
def solve():
    data = request.get_json(force=True, silent=True) or {}
    model = data.get("model")
    if model not in STATE["models"]:
        return jsonify({"error": "modelo desconhecido ou nao local"}), 400
    strategies = [s for s in data.get("strategies", []) if s in STRATEGIES]
    if not strategies:
        return jsonify({"error": "escolhe pelo menos uma estrategia"}), 400

    gold = None
    if data.get("case_index") is not None:
        try:
            c = STATE["cases"][int(data["case_index"])]
        except (ValueError, IndexError):
            return jsonify({"error": "caso inexistente"}), 400
        story, question = c["story"], c["question"]
        choices, gold = list(c["choices"]), int(c["answer_index"])
    else:
        story = str(data.get("story", "")).strip()
        question = str(data.get("question", "")).strip() or "Who is the most likely culprit?"
        choices = [str(x).strip() for x in data.get("choices", []) if str(x).strip()]
        if len(story) < 20 or len(story) > 20000:
            return jsonify({"error": "o texto do misterio deve ter entre 20 e 20000 caracteres"}), 400
        if not 2 <= len(choices) <= 4:
            return jsonify({"error": "indica entre 2 e 4 suspeitos (um por linha)"}), 400

    if data.get("swap"):
        choices = choices[::-1]
        if gold is not None:
            gold = len(choices) - 1 - gold

    guess_name = data.get("guess")
    guess_correct = None
    if guess_name is not None and gold is not None:
        guess_correct = guess_name == choices[gold]

    case_dict = {"story": story, "question": question, "choices": choices}
    llm = get_llm(model)
    results = []
    with _lock:
        for s in strategies:
            t0 = time.time()
            raw = llm.ask(build_prompt(case_dict, s), system=SYSTEM)
            dt = time.time() - t0
            pred = parse_answer(raw)
            if pred is not None and pred >= len(choices):
                pred = None
            r = {"strategy": s, "raw": raw, "seconds": round(dt, 1),
                 "letter": "ABCDEFGH"[pred] if pred is not None else None,
                 "name": choices[pred] if pred is not None else None,
                 "correct": None if gold is None else (pred == gold)}
            if not raw.strip():
                r["error"] = ("O modelo nao respondeu. O Ollama esta aberto e o modelo "
                              "descarregado (ollama list)?")
            results.append(r)

    return jsonify({"results": results, "choices": choices,
                    "gold_name": choices[gold] if gold is not None else None,
                    "guess": guess_name, "guess_correct": guess_correct})


PAGE = r'''<!doctype html>
<html lang="pt">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LLM Detective</title>
<style>
:root{--bg:#f6f5f1;--fg:#1f1f1c;--muted:#6a6a63;--card:#ffffff;--line:#dcdbd3;--accent:#2f5d50;--accent-fg:#ffffff;--ok:#1b7a49;--bad:#b3261e;--warn:#8a6100;--chip:#ecebe4}
@media (prefers-color-scheme:dark){:root{--bg:#151614;--fg:#ecebe4;--muted:#9c9b92;--card:#1e1f1c;--line:#34352f;--accent:#7fc4ae;--accent-fg:#10201a;--ok:#5fcb91;--bad:#ff8f86;--warn:#e6b84a;--chip:#2a2b27}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:860px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:1.6rem;margin:0}
header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:4px}
.badge{font-size:.78rem;padding:2px 10px;border:1px solid var(--accent);color:var(--accent);border-radius:999px}
.sub{color:var(--muted);margin:0 0 20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:16px}
.tabs{display:flex;gap:8px;margin-bottom:12px}
.tab{background:none;border:1px solid var(--line);color:var(--fg);padding:6px 14px;border-radius:8px;cursor:pointer;font:inherit}
.tab[aria-selected=true]{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}
label.field{display:block;font-size:.85rem;color:var(--muted);margin:10px 0 4px}
select,input[type=text],textarea{width:100%;font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px}
textarea{min-height:140px;resize:vertical}
.row{display:flex;gap:12px;flex-wrap:wrap;align-items:end}
.row>*{flex:1 1 200px}
button.primary{background:var(--accent);color:var(--accent-fg);border:0;border-radius:8px;padding:10px 20px;font:inherit;font-weight:600;cursor:pointer}
button.primary:disabled{opacity:.55;cursor:wait}
button.ghost{background:none;border:1px solid var(--line);color:var(--fg);border-radius:8px;padding:8px 12px;font:inherit;cursor:pointer}
#story{white-space:pre-wrap;max-height:320px;overflow:auto;border:1px solid var(--line);border-radius:8px;padding:12px;background:var(--bg)}
.choice{display:block;padding:6px 0;cursor:pointer}
.opts{display:flex;gap:18px;flex-wrap:wrap;margin:14px 0}
.opts label{display:flex;gap:6px;align-items:center}
.res-head{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.res-head h3{margin:0;font-size:1.05rem}
.chip{background:var(--chip);border-radius:999px;padding:2px 10px;font-size:.88rem}
.ok{color:var(--ok);font-weight:600}.bad{color:var(--bad);font-weight:600}.warn{color:var(--warn)}
.muted{color:var(--muted);font-size:.88rem}
details{margin-top:8px}
pre{white-space:pre-wrap;word-break:break-word;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px;max-height:340px;overflow:auto;font-size:.88rem}
#status{min-height:1.4em}
</style>
</head>
<body>
<main>
<header><h1>LLM Detective</h1><span class="badge">100% local</span></header>
<p class="sub">Escolhe um mistério, tenta resolvê-lo e vê o que os modelos pensam. Os modelos correm no teu computador.</p>
<p id="warn" class="warn"></p>

<section class="card">
  <div class="tabs" role="tablist">
    <button class="tab" role="tab" id="tab-musr" aria-selected="true">Caso do MuSR</button>
    <button class="tab" role="tab" id="tab-custom" aria-selected="false">O meu mistério</button>
  </div>

  <div id="panel-musr">
    <div class="row">
      <div><label class="field" for="case">Caso</label><select id="case"></select></div>
      <div style="flex:0 0 auto"><button class="ghost" id="random">Caso ao acaso</button></div>
    </div>
    <label class="field">História</label>
    <div id="story"></div>
    <p><strong id="question"></strong></p>
    <div id="choices"></div>
    <p class="muted">Opcional: escolhe o teu palpite antes de ver os modelos.</p>
  </div>

  <div id="panel-custom" hidden>
    <label class="field" for="cstory">Texto do mistério (cola aqui, de preferência em inglês)</label>
    <textarea id="cstory" placeholder="The museum's jade statue vanished between 9:00 and 9:30 pm. ..."></textarea>
    <label class="field" for="cquestion">Pergunta</label>
    <input type="text" id="cquestion" value="Who is the most likely culprit?">
    <label class="field" for="cchoices">Suspeitos (um por linha, 2 a 4)</label>
    <textarea id="cchoices" style="min-height:80px" placeholder="Rui&#10;Ana&#10;Paulo"></textarea>
  </div>
</section>

<section class="card">
  <div class="row">
    <div><label class="field" for="model">Modelo (local)</label><select id="model"></select></div>
  </div>
  <div class="opts">
    <label><input type="checkbox" class="strat" value="direct" checked> Direta</label>
    <label><input type="checkbox" class="strat" value="cot" checked> Passo a passo (cot)</label>
    <label><input type="checkbox" class="strat" value="detective" checked> Detetive (2 fases)</label>
    <label><input type="checkbox" id="swap"> Inverter a ordem dos suspeitos</label>
  </div>
  <button class="primary" id="solve">Resolver</button>
  <p id="status" class="muted" aria-live="polite"></p>
</section>

<section id="results"></section>
</main>

<script>
const $ = s => document.querySelector(s);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const LABEL = {direct: 'Direta', cot: 'Passo a passo (cot)', detective: 'Detetive (2 fases)'};
let current = null, tab = 'musr';

async function init() {
  const info = await (await fetch('/api/info')).json();
  info.models.forEach(m => { const o = el('option', null, m); o.value = m; $('#model').appendChild(o); });
  if (!info.models.length) $('#warn').textContent = 'Nenhum modelo local no models.json. Confirma o ficheiro (ou usa --mock).';
  info.cases.forEach(c => { const o = el('option', null, c.id); o.value = c.i; $('#case').appendChild(o); });
  if (info.cases.length) loadCase(info.cases[0].i);
  else $('#story').textContent = 'Sem casos. Corre "python export_cases.py" para criar data/musr_sample.jsonl.';
}

async function loadCase(i) {
  current = await (await fetch('/api/case/' + i)).json();
  $('#case').value = i;
  renderCase();
}

function shown() { const ch = current.choices.slice(); if ($('#swap').checked) ch.reverse(); return ch; }

function renderCase() {
  if (!current) return;
  $('#story').textContent = current.story;
  $('#question').textContent = current.question;
  const box = $('#choices'); box.replaceChildren();
  shown().forEach((name, k) => {
    const lab = el('label', 'choice');
    const r = document.createElement('input'); r.type = 'radio'; r.name = 'guess'; r.value = name;
    lab.appendChild(r); lab.appendChild(document.createTextNode(' ' + 'ABCDEFGH'[k] + '. ' + name));
    box.appendChild(lab);
  });
  $('#results').replaceChildren();
}

function setTab(t) {
  tab = t;
  $('#panel-musr').hidden = t !== 'musr'; $('#panel-custom').hidden = t !== 'custom';
  $('#tab-musr').setAttribute('aria-selected', t === 'musr'); $('#tab-custom').setAttribute('aria-selected', t === 'custom');
  $('#results').replaceChildren(); $('#status').textContent = '';
}

function setBusy(b) {
  $('#solve').disabled = b;
  $('#status').textContent = b ? 'A pensar... os modelos locais podem demorar 10 a 60 s por estratégia.' : '';
}

async function solve() {
  const strategies = [...document.querySelectorAll('.strat:checked')].map(x => x.value);
  if (!strategies.length) { $('#status').textContent = 'Escolhe pelo menos uma estratégia.'; return; }
  const body = {model: $('#model').value, strategies, swap: $('#swap').checked};
  if (tab === 'musr') {
    if (!current) return;
    body.case_index = Number($('#case').value);
    const g = document.querySelector('input[name=guess]:checked'); if (g) body.guess = g.value;
  } else {
    body.story = $('#cstory').value; body.question = $('#cquestion').value; body.choices = $('#cchoices').value.split('\n');
  }
  setBusy(true); $('#results').replaceChildren();
  try {
    const r = await fetch('/api/solve', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || ('erro ' + r.status));
    render(data);
    $('#results').scrollIntoView({behavior: 'smooth', block: 'start'});
  } catch (e) {
    const c = el('div', 'card'); c.appendChild(el('span', 'bad', 'Erro: ' + e.message)); $('#results').appendChild(c);
  } finally { setBusy(false); }
}

function render(d) {
  const out = $('#results');
  if (d.gold_name !== null) {
    const c = el('div', 'card');
    c.appendChild(el('div', null, 'Resposta certa: ' + d.gold_name));
    if (d.guess !== null && d.guess !== undefined) {
      const p = el('div', null, 'O teu palpite: ' + d.guess + ' · ');
      p.appendChild(el('span', d.guess_correct ? 'ok' : 'bad', d.guess_correct ? 'certo' : 'errado'));
      c.appendChild(p);
    }
    out.appendChild(c);
  }
  d.results.forEach(r => {
    const c = el('div', 'card');
    const h = el('div', 'res-head');
    h.appendChild(el('h3', null, LABEL[r.strategy] || r.strategy));
    h.appendChild(el('span', 'chip', r.letter ? (r.letter + ' · ' + r.name) : 'sem resposta válida'));
    if (r.correct !== null) h.appendChild(el('span', r.correct ? 'ok' : 'bad', r.correct ? 'Certo' : 'Errado'));
    h.appendChild(el('span', 'muted', r.seconds + ' s'));
    c.appendChild(h);
    if (r.error) c.appendChild(el('p', 'bad', r.error));
    const det = el('details'); det.appendChild(el('summary', null, 'Ver a resposta completa do modelo'));
    det.appendChild(el('pre', null, r.raw || '(vazia)')); c.appendChild(det);
    out.appendChild(c);
  });
}

$('#tab-musr').onclick = () => setTab('musr');
$('#tab-custom').onclick = () => setTab('custom');
$('#case').onchange = e => loadCase(e.target.value);
$('#random').onclick = () => { const n = $('#case').options.length; if (n) loadCase($('#case').options[Math.floor(Math.random() * n)].value); };
$('#swap').onchange = () => { if (tab === 'musr') renderCase(); };
$('#solve').onclick = solve;
init();
</script>
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="models.json")
    ap.add_argument("--cases", default=None)
    ap.add_argument("--port", type=int, default=5055)
    ap.add_argument("--mock", action="store_true", help="modelo falso, so para testar a interface")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    STATE["models"] = load_models(args.config, args.mock)
    STATE["cases"] = load_cases(args.cases)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Modelos locais: {list(STATE['models']) or 'nenhum'} | casos: {len(STATE['cases'])}")
    print(f"A abrir {url} (Ctrl+C para sair)")
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
