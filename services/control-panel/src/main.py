"""Control Panel - operator dashboard for the PyraClaw mesh.

Aggregates /health across configured services. Inline HTML SPA - no build,
no CDN, works offline. Read-only.

Endpoints:
  GET /health          own liveness
  GET /api/targets     configured monitor targets
  GET /api/aggregate   poll all targets, JSON snapshot
  GET / , /dashboard   the HTML dashboard

Targets via PYRACLAW_MONITOR_TARGETS env (comma-separated name=url pairs).
Defaults to the in-mesh services.

Patent Pending: PCT/EP2025/080977 | A-GRADE INVENTIONS (professor/PhD level) | ORCID: 0009-0001-9561-5483
"""
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any

import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SERVICE_NAME = "control-panel"
SERVICE_VERSION = "1.0.0"
PORT = int(os.environ.get("PORT", "8011"))
START_TIME = time.time()

DEFAULT_TARGETS = {
    "kimi-agent":       os.environ.get("KIMI_AGENT_URL", "http://kimi-agent:8012"),
    "erc7007-verifier": os.environ.get("VERIFIER_URL", "http://erc7007-verifier:8010"),
    "evidence-ledger":  os.environ.get("LEDGER_URL", "http://evidence-ledger:8009"),
}


def _parse_targets() -> Dict[str, str]:
    raw = os.environ.get("PYRACLAW_MONITOR_TARGETS", "").strip()
    if not raw:
        return dict(DEFAULT_TARGETS)
    targets = {}
    for pair in raw.split(","):
        pair = pair.strip()
        if "=" in pair:
            name, _, url = pair.partition("=")
            if name.strip() and url.strip():
                targets[name.strip()] = url.strip()
    return targets or dict(DEFAULT_TARGETS)


TARGETS = _parse_targets()

app = FastAPI(title="PyraClaw Control Panel", version=SERVICE_VERSION,
              description=__doc__)

try:
    from services._shared import harden
    harden(app, service_name=SERVICE_NAME)
except ImportError:
    pass


@app.get("/health")
def health():
    return {
        "status": "operational",
        "service": SERVICE_NAME,
        "version": SERVICE_VERSION,
        "uptime_s": round(time.time() - START_TIME, 1),
        "monitored_targets": len(TARGETS),
    }


@app.get("/api/targets")
def api_targets():
    return {"targets": TARGETS, "count": len(TARGETS)}


def _probe(name: str, url: str) -> Dict[str, Any]:
    try:
        with httpx.Client(timeout=4.0) as c:
            r = c.get(f"{url.rstrip('/')}/health")
        if r.status_code == 200:
            return {"name": name, "url": url, "reachable": True,
                    "status": 200, "data": r.json()}
        return {"name": name, "url": url, "reachable": False,
                "status": r.status_code, "data": None}
    except Exception as e:
        return {"name": name, "url": url, "reachable": False,
                "error": repr(e)[:140]}


@app.get("/api/aggregate")
def api_aggregate():
    results = [_probe(n, u) for n, u in TARGETS.items()]
    reachable = sum(1 for r in results if r.get("reachable"))
    return {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": {"total": len(results), "reachable": reachable,
                    "down": len(results) - reachable},
        "services": results,
    }


DASHBOARD_HTML = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PyraClaw - Control Panel</title>
<style>
  :root{--bg:#0b1014;--bg2:#11181f;--line:#1f2a33;--ink:#e6edf3;
        --dim:#7d8590;--ok:#3fb950;--err:#f85149;--accent:#58a6ff;
        --mono:ui-monospace,SFMono-Regular,Menlo,monospace;}
  *{box-sizing:border-box;}
  body{margin:0;background:var(--bg);color:var(--ink);
       font:14px/1.5 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;}
  header{padding:18px 28px;border-bottom:1px solid var(--line);
         display:flex;justify-content:space-between;align-items:center;
         background:linear-gradient(180deg,#10171f,#0b1014);}
  header h1{margin:0;font-size:18px;letter-spacing:.4px;}
  header .meta{color:var(--dim);font:12px var(--mono);}
  main{max-width:1100px;margin:0 auto;padding:22px 28px 60px;}
  .bar{display:flex;gap:18px;margin-bottom:18px;font:13px var(--mono);}
  .bar .stat{padding:6px 14px;border:1px solid var(--line);border-radius:6px;
             background:var(--bg2);}
  .bar .ok{color:var(--ok);} .bar .err{color:var(--err);}
  .grid{display:grid;gap:14px;
        grid-template-columns:repeat(auto-fit,minmax(300px,1fr));}
  .card{background:var(--bg2);border:1px solid var(--line);border-radius:8px;
        padding:16px;display:flex;flex-direction:column;gap:8px;}
  .card.up{border-left:3px solid var(--ok);}
  .card.down{border-left:3px solid var(--err);}
  .card h2{margin:0;font-size:14px;font-family:var(--mono);}
  .pill{display:inline-block;padding:2px 8px;border-radius:99px;
        font:11px var(--mono);border:1px solid var(--line);}
  .pill.ok{color:var(--ok);border-color:#1f5128;background:#0d2913;}
  .pill.err{color:var(--err);border-color:#5d1f1f;background:#290e0e;}
  .row{display:flex;justify-content:space-between;font:12px var(--mono);
       padding:3px 0;border-bottom:1px dashed var(--line);}
  .row:last-child{border-bottom:none;}
  .row .k{color:var(--dim);}
  .auth{display:flex;gap:8px;align-items:center;}
  .auth input{background:var(--bg);border:1px solid var(--line);color:var(--ink);
              padding:4px 8px;border-radius:4px;font:12px var(--mono);width:240px;}
  button{background:var(--accent);color:#0b1014;border:0;padding:5px 14px;
         border-radius:4px;font-weight:600;cursor:pointer;}
  button.ghost{background:transparent;color:var(--accent);
               border:1px solid var(--line);}
  .footer{margin-top:30px;color:var(--dim);font:11px var(--mono);
          text-align:center;}
</style></head><body>
<header>
  <div><h1>PyraClaw - Control Panel</h1>
       <div class="meta" id="meta">loading...</div></div>
  <div class="auth">
    <input id="apikey" placeholder="API key (Bearer) - blank if open"/>
    <button class="ghost" onclick="saveKey()">Save</button>
    <button onclick="refresh()">Refresh</button>
  </div>
</header>
<main>
  <div class="bar" id="bar"></div>
  <div class="grid" id="grid"></div>
  <div class="footer" id="footer"></div>
</main>
<script>
const $=s=>document.querySelector(s);
const KEY='pyraclaw.cp.apikey';
function saveKey(){const v=$('#apikey').value.trim();
  if(v)localStorage.setItem(KEY,v);else localStorage.removeItem(KEY);refresh();}
function loadKey(){const v=localStorage.getItem(KEY)||'';$('#apikey').value=v;return v;}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function pill(c,t){return `<span class="pill ${c}">${t}</span>`;}
function row(k,v){return `<div class="row"><span class="k">${k}</span><span>${v}</span></div>`;}
async function api(p){const h={};const k=loadKey();
  if(k)h['Authorization']='Bearer '+k;
  const r=await fetch(p,{headers:h});
  if(r.status===401)throw new Error('Unauthorized - set API key above');
  return r.json();}
function card(s){
  const up=s.reachable;
  const d=s.data||{};
  let body=row('url',esc(s.url));
  if(up){
    body+=row('status',pill('ok',d.status||'operational'));
    body+=row('version',esc(d.version||'?'));
    body+=row('uptime',(d.uptime_s??'?')+' s');
  }else{
    body+=row('status',pill('err','DOWN'));
    if(s.error)body+=row('error',esc(s.error.slice(0,60)));
    else if(s.status)body+=row('http',s.status);
  }
  return `<div class="card ${up?'up':'down'}">
    <h2>${esc(s.name)}</h2>${body}</div>`;
}
async function refresh(){
  try{
    const a=await api('/api/aggregate');
    const s=a.summary;
    $('#bar').innerHTML=
      `<div class="stat">targets: ${s.total}</div>`+
      `<div class="stat ok">up: ${s.reachable}</div>`+
      `<div class="stat err">down: ${s.down}</div>`;
    $('#grid').innerHTML=a.services.map(card).join('');
    $('#meta').textContent='snapshot '+a.ts+' - auto-refresh 10s';
    $('#footer').textContent='PyraClaw - Patent Pending PCT/EP2025/080977 - ORCID 0009-0001-9561-5483';
  }catch(e){
    $('#meta').innerHTML=`<span style="color:#f85149">${esc(e.message)}</span>`;
  }
}
loadKey();refresh();setInterval(refresh,10000);
</script></body></html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(DASHBOARD_HTML)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(DASHBOARD_HTML)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
