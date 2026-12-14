"""MindMesh HUD v2 HTTP Server (port 8088).

Serves:
- GET / or GET /hud : Dark/transparent HUD v2 overlay with zero-cooldown controls,
  Peer Companion Mode (Kirby + Bugdroid), Masking & Scanning Reticle Mode,
  and Swappable Actor & Swarm Registry (mini-Bugdroid worker sprites).
- GET /hud/actor    : Current active actor & available manifests.
- POST /hud/actor   : Runtime switch (`{"actor": "kirby" | "bugdroid_core" | "bugdroid_worker_swarm"}`).
- POST /hud/mask    : Toggle scan reticle & privacy redaction boxes.
- GET /hud/state    : Full JSON snapshot (active actor, mask state, SSE telemetry).
- GET /health       : Health check.
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional

from .actor_registry import ActorRegistry
from .sse_relay_client import SSERelayClient


HUD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>MindMesh HUD v2 — Kirby & Bugdroid</title>
<style>
  :root {
    --bg: rgba(10, 12, 18, 0.72);
    --border: rgba(255, 255, 255, 0.14);
    --text: #e6edf3;
    --muted: #8b949e;
    --kirby: #ff7eb6;
    --bugdroid: #3ddc84;
    --cyan: #00e5ff;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: transparent; color: var(--text);
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    overflow: hidden;
  }
  #reticle-canvas {
    position: fixed; inset: 0; width: 100vw; height: 100vh;
    pointer-events: none; /* click-passthrough */
    z-index: 10;
  }
  #hud-dock {
    position: fixed; top: 14px; right: 14px; width: 340px;
    background: var(--bg); backdrop-filter: blur(10px);
    border: 1px solid var(--border); border-radius: 12px;
    padding: 12px; z-index: 20;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.45);
  }
  .row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .title { font-size: 13px; font-weight: 700; letter-spacing: 0.4px; }
  .badge { font-size: 11px; padding: 2px 6px; border-radius: 6px; border: 1px solid var(--border); color: var(--muted); }
  .controls { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0; }
  button {
    background: rgba(255,255,255,0.06); color: var(--text);
    border: 1px solid var(--border); border-radius: 6px;
    padding: 5px 8px; font-size: 11px; cursor: pointer;
    transition: none; /* zero-cooldown */
  }
  button:hover { background: rgba(255,255,255,0.14); }
  button.active { border-color: var(--bugdroid); color: var(--bugdroid); }
  .card {
    background: rgba(0,0,0,0.28); border: 1px solid var(--border);
    border-radius: 8px; padding: 8px; margin-top: 8px; font-size: 11px;
  }
  .swarm-grid { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .mini-bot {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 3px 6px; border-radius: 6px;
    border: 1px solid rgba(61,220,132,0.35); font-size: 10px;
  }
</style>
</head>
<body>
<canvas id="reticle-canvas"></canvas>
<div id="hud-dock">
  <div class="row">
    <span class="title">MindMesh HUD v2</span>
    <span id="sse-badge" class="badge">SSE: ...</span>
  </div>
  <div class="controls">
    <button onclick="switchActor('kirby')" id="btn-kirby">Kirby</button>
    <button onclick="switchActor('car_fox')" id="btn-car_fox">🦊 CarFox</button>
    <button onclick="switchActor('mynt_fox')" id="btn-mynt_fox">🌿 Mynt Fox</button>
    <button onclick="switchActor('bugdroid_core')" id="btn-bugdroid_core">Bugdroid</button>
    <button onclick="switchActor('bugdroid_worker_swarm')" id="btn-bugdroid_worker_swarm">Swarm</button>
    <button onclick="toggleScan()" id="btn-scan">Scan Reticle</button>
  </div>
  <div class="card" id="kirby-card">Kirby (Node-B): loading...</div>
  <div class="card" id="bugdroid-card">Bugdroid (Node-A): loading...</div>
  <div class="card">
    <div>Swarm Species (<span id="swarm-count">0</span>)</div>
    <div class="swarm-grid" id="swarm-grid"></div>
  </div>
</div>
<script>
const canvas = document.getElementById('reticle-canvas');
const ctx = canvas.getContext('2d');
let scanSweepY = 0;
let latestState = null;

function resize() {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
}
window.addEventListener('resize', resize);
resize();

async function switchActor(actor) {
  await fetch('/hud/actor', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({actor})
  });
  await refreshState();
}

async function toggleScan() {
  const cur = latestState && latestState.mask ? latestState.mask.scan_active : false;
  await fetch('/hud/mask', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({scan_active: !cur})
  });
  await refreshState();
}

async function refreshState() {
  const res = await fetch('/hud/state');
  latestState = await res.json();
  document.getElementById('sse-badge').textContent =
    latestState.telemetry.sse_connected ? 'SSE :8765 LIVE' : 'SSE :8765 [generated]';

  ['kirby', 'car_fox', 'mynt_fox', 'bugdroid_core', 'bugdroid_worker_swarm'].forEach(id => {
    const el = document.getElementById('btn-' + id);
    if (el) el.classList.toggle('active', latestState.actor.active_actor === id);
  });

  const k = latestState.telemetry.kirby;
  const activeName = (latestState.actor && latestState.actor.manifest && latestState.actor.manifest.display_name) || 'Kirby';
  document.getElementById('kirby-card').textContent =
    `${activeName} [${k.state}] (${k.source}) — ${k.vitals.node || 'Node-B'}`;

  const b = latestState.telemetry.bugdroid;
  document.getElementById('bugdroid-card').textContent =
    `Bugdroid [${b.state}] (${b.source}) — ${b.vitals.avf_debian_vm || ''} | TPU ${b.vitals.tpu_litert_load_pct ?? '?'}%`;

  const workers = latestState.telemetry.swarm_workers || [];
  document.getElementById('swarm-count').textContent = workers.length;
  const grid = document.getElementById('swarm-grid');
  grid.innerHTML = workers.map(w =>
    `<span class="mini-bot">🤖 ${w.id} (${w.state})</span>`
  ).join('');
}

function drawReticle() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (latestState && latestState.mask && latestState.mask.scan_active) {
    ctx.strokeStyle = 'rgba(61, 220, 132, 0.16)';
    ctx.lineWidth = 1;
    for (let x = 100; x < canvas.width; x += 100) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
    }
    for (let y = 100; y < canvas.height; y += 100) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(canvas.width, y); ctx.stroke();
    }
    scanSweepY = (scanSweepY + 3) % canvas.height;
    ctx.strokeStyle = 'rgba(0, 229, 255, 0.55)';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(0, scanSweepY); ctx.lineTo(canvas.width, scanSweepY); ctx.stroke();
  }
  requestAnimationFrame(drawReticle);
}

refreshState();
setInterval(refreshState, 1500);
requestAnimationFrame(drawReticle);
</script>
</body>
</html>
"""


def make_handler(registry: ActorRegistry, sse: SSERelayClient):
    class HudV2Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> Optional[Dict[str, Any]]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else None
            except json.JSONDecodeError:
                return None

        def do_GET(self) -> None:
            if self.path in ("/", "/hud"):
                body = HUD_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/hud/actor":
                self._send_json(200, registry.get_active_actor())
            elif self.path == "/hud/state":
                self._send_json(
                    200,
                    {
                        "actor": registry.get_active_actor(),
                        "mask": registry.get_mask_state(),
                        "telemetry": sse.snapshot(),
                    },
                )
            elif self.path == "/health":
                self._send_json(200, {"status": "ok", "version": "2.0.0"})
            else:
                self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            data = self._read_json()
            if data is None:
                self._send_json(400, {"error": "invalid_json"})
                return
            if self.path == "/hud/actor":
                actor_id = data.get("actor", "")
                try:
                    res = registry.set_active_actor(actor_id)
                    self._send_json(200, res)
                except KeyError:
                    self._send_json(
                        400,
                        {"error": "unknown_actor", "available": registry.list_actors()},
                    )
            elif self.path == "/hud/mask":
                res = registry.set_mask_state(
                    scan_active=data.get("scan_active"),
                    scan_mode=data.get("scan_mode"),
                    redaction_boxes=data.get("redaction_boxes"),
                )
                self._send_json(200, {"status": "ok", "mask": res})
            else:
                self._send_json(404, {"error": "not_found"})

    return HudV2Handler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8088,
    registry: Optional[ActorRegistry] = None,
    sse: Optional[SSERelayClient] = None,
) -> ThreadingHTTPServer:
    reg = registry or ActorRegistry()
    client = sse or SSERelayClient()
    return ThreadingHTTPServer((host, port), make_handler(reg, client))


def main() -> None:
    parser = argparse.ArgumentParser(description="MindMesh HUD v2 Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8088)
    args = parser.parse_args()

    reg = ActorRegistry()
    sse = SSERelayClient()
    sse.start()
    server = create_server(args.host, args.port, reg, sse)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sse.stop()
        server.shutdown()


if __name__ == "__main__":
    main()
