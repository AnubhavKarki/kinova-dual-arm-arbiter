"""Local web-based digital twin. SIMULATED MOTION. No Antioch/Isaac required.

Serves a workspace visualisation at http://localhost:8080
WebSocket state feed at ws://localhost:8765

Ports (same as Antioch twin):
  56321 - Arm A joint stream (alloy-kinova-v1)
  56322 - Arm B joint stream (alloy-kinova-v1)
  56323 - Preview commands from arbiter CLI
  8080  - Browser UI
  8765  - WebSocket feed

Usage:
  uv run python -m sim.web_twin
"""
from __future__ import annotations

import asyncio
import http.server
import json
import socket
import threading
import time
from pathlib import Path

import websockets

from kinova.transport import KinovaServer, JOINT_KEYS

HTTP_PORT = 8080
WS_PORT = 8765
CMD_PORT = 56323
STALE_S = 0.5

HTML = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Kinova Dual-Arm Twin [SIMULATED]</title>
<style>
body{background:#0a0a0f;color:#e0e0e0;font-family:monospace;margin:0;display:flex;height:100vh;overflow:hidden}
#left{flex:1;display:flex;flex-direction:column}
#topbar{padding:6px 12px;background:#100a00;display:flex;align-items:center;gap:10px;font-size:.8em}
#canvas-wrap{flex:1;display:flex;justify-content:center;align-items:center;background:#0d0d14}
canvas{cursor:crosshair}
#right{width:300px;background:#111;padding:14px;overflow-y:auto;display:flex;flex-direction:column;gap:10px}
.badge{background:#332200;color:#ffaa00;padding:2px 7px;border-radius:2px;font-size:.7em}
.decision{font-size:1.3em;font-weight:bold;padding:10px 12px;border-radius:4px}
.a{background:#0a2a18;color:#44ff88;border-left:4px solid #44ff88}
.b{background:#0a1428;color:#4488ff;border-left:4px solid #4488ff}
.none{background:#2a0a0a;color:#ff5555;border-left:4px solid #ff5555}
.waiting{background:#1a1a1a;color:#888;border-left:4px solid #444}
.label{font-size:.7em;color:#666;text-transform:uppercase;letter-spacing:1px;margin-bottom:3px}
.arm-box{padding:8px;border-radius:3px}
.arm-a-box{border-left:3px solid #44ff88}
.arm-b-box{border-left:3px solid #4488ff}
.jr{display:flex;justify-content:space-between;font-size:.78em;padding:1px 0;color:#bbb}
.logrow{font-size:.72em;padding:3px 0;border-bottom:1px solid #1a1a1a}
#conn{margin-left:auto}
</style>
</head>
<body>
<div id="left">
  <div id="topbar">
    <b style="color:#ffaa00">KINOVA DUAL-ARM TWIN</b>
    <span class="badge">SIMULATED MOTION</span>
    <span class="badge">ARM B POSE ASSUMED</span>
    <span class="badge">ENVELOPE APPROXIMATE</span>
    <span id="conn" style="color:#666">&#9679; disconnected</span>
  </div>
  <div id="canvas-wrap"><canvas id="c"></canvas></div>
</div>
<div id="right">
  <div>
    <div class="label">Decision</div>
    <div id="dec" class="decision waiting">Waiting for target&hellip;</div>
  </div>
  <div>
    <div class="label">Reason</div>
    <div id="rsn" style="font-size:.8em;color:#aaa">--</div>
  </div>
  <div class="arm-box arm-a-box">
    <div class="label">Arm A &nbsp;<span class="badge">SIMULATED</span></div>
    <div id="ja">--</div>
  </div>
  <div class="arm-box arm-b-box">
    <div class="label">Arm B &nbsp;<span class="badge">SIMULATED &middot; POSE ASSUMED</span></div>
    <div id="jb">--</div>
  </div>
  <div>
    <div class="label">Log</div>
    <div id="log"></div>
  </div>
</div>
<script>
const CFG={
  arm_a:{x:0,y:0,col:'#44ff88',r:[0.15,0.90]},
  arm_b:{x:0.80,y:0,col:'#4488ff',r:[0.15,0.90]},
  sz:{x1:0.10,x2:0.70,y1:-0.45,y2:0.45},
  ws:{x1:-0.55,x2:1.45,y1:-0.75,y2:0.75}
};
const cv=document.getElementById('c');
const ct=cv.getContext('2d');
let S={ja:null,jb:null,target:null,winner:null,reason:'--'};
const LOG=[];

function resize(){
  const wrap=document.getElementById('canvas-wrap');
  const sz=Math.min(wrap.clientWidth-20,wrap.clientHeight-20);
  cv.width=sz; cv.height=sz; draw();
}
window.addEventListener('resize',resize);

function w2c(wx,wy){
  const m=36,W=cv.width,H=cv.height;
  const c=CFG.ws;
  const sx=(W-2*m)/(c.x2-c.x1),sy=(H-2*m)/(c.y2-c.y1);
  const sc=Math.min(sx,sy);
  return [(m+(wx-c.x1)*sc),(H-m-(wy-c.y1)*sc),sc];
}

function draw(){
  const W=cv.width,H=cv.height;
  ct.clearRect(0,0,W,H);
  ct.fillStyle='#0d0d14'; ct.fillRect(0,0,W,H);
  // grid
  ct.strokeStyle='#1a1a2a'; ct.lineWidth=1;
  for(let x=-0.5;x<=1.4;x+=0.2){const[cx,cy]=w2c(x,CFG.ws.y1);const[cx2,cy2]=w2c(x,CFG.ws.y2);ct.beginPath();ct.moveTo(cx,cy);ct.lineTo(cx2,cy2);ct.stroke();}
  for(let y=-0.7;y<=0.7;y+=0.2){const[cx,cy]=w2c(CFG.ws.x1,y);const[cx2,cy2]=w2c(CFG.ws.x2,y);ct.beginPath();ct.moveTo(cx,cy);ct.lineTo(cx2,cy2);ct.stroke();}
  // shared zone
  const[zx1,zy1]=w2c(CFG.sz.x1,CFG.sz.y2);
  const[zx2,zy2,sc]=w2c(CFG.sz.x2,CFG.sz.y1);
  ct.fillStyle='#ffaa0012'; ct.fillRect(zx1,zy1,zx2-zx1,zy2-zy1);
  ct.strokeStyle='#ffaa0050'; ct.lineWidth=1.5; ct.setLineDash([5,4]);
  ct.strokeRect(zx1,zy1,zx2-zx1,zy2-zy1); ct.setLineDash([]);
  ct.fillStyle='#ffaa0070'; ct.font=`${Math.max(9,sc*0.045)}px monospace`;
  ct.fillText('SHARED ZONE',zx1+5,zy1+14);
  // arms
  for(const[id,arm] of Object.entries({arm_a:CFG.arm_a,arm_b:CFG.arm_b})){
    const[ax,ay,s]=w2c(arm.x,arm.y);
    ct.beginPath(); ct.arc(ax,ay,arm.r[1]*s,0,2*Math.PI);
    ct.fillStyle=arm.col+'12'; ct.fill();
    ct.strokeStyle=arm.col+'60'; ct.lineWidth=1.5; ct.stroke();
    ct.beginPath(); ct.arc(ax,ay,arm.r[0]*s,0,2*Math.PI);
    ct.fillStyle='#0d0d14'; ct.fill();
    ct.strokeStyle=arm.col+'40'; ct.lineWidth=1; ct.stroke();
    ct.beginPath(); ct.arc(ax,ay,7,0,2*Math.PI);
    ct.fillStyle=arm.col; ct.fill();
    ct.fillStyle=arm.col; ct.font=`bold ${Math.max(10,s*0.055)}px monospace`;
    ct.fillText(id.replace('_',' ').toUpperCase(),ax+11,ay-7);
    ct.fillStyle='#777'; ct.font=`${Math.max(8,s*0.04)}px monospace`;
    ct.fillText(`(${arm.x.toFixed(2)},${arm.y.toFixed(2)})`,ax+11,ay+8);
  }
  // target
  if(S.target){
    const[tx,ty,s]=w2c(S.target[0],S.target[1]);
    const col=S.winner==='arm_a'?'#44ff88':S.winner==='arm_b'?'#4488ff':'#ff5555';
    if(S.winner){const arm=CFG[S.winner];if(arm){const[ax,ay]=w2c(arm.x,arm.y);ct.beginPath();ct.moveTo(ax,ay);ct.lineTo(tx,ty);ct.strokeStyle=col+'70';ct.lineWidth=2;ct.setLineDash([4,3]);ct.stroke();ct.setLineDash([]);}}
    ct.beginPath();ct.arc(tx,ty,22,0,2*Math.PI);ct.strokeStyle=col+'30';ct.lineWidth=2;ct.stroke();
    ct.beginPath();ct.arc(tx,ty,6,0,2*Math.PI);ct.fillStyle=col;ct.fill();
    ct.fillStyle=col;ct.font=`bold ${Math.max(9,s*0.05)}px monospace`;
    ct.fillText(`(${S.target[0].toFixed(2)},${S.target[1].toFixed(2)},${S.target[2].toFixed(2)})`,tx+10,ty-8);
  }
  // scale
  const[sx0,sy0,s0]=w2c(CFG.ws.x1+0.05,CFG.ws.y1+0.05);
  ct.fillStyle='#444';ct.fillRect(sx0,sy0-2,s0*0.5,3);
  ct.fillStyle='#777';ct.font='9px monospace';ct.fillText('0.5 m',sx0,sy0-6);
}

function fmtJoints(j){
  if(!j)return '<span style="color:#555">no data</span>';
  return Object.entries(j).map(([k,v])=>`<div class="jr"><span>${k}</span><span>${v.toFixed(1)}&deg;</span></div>`).join('');
}
function updUI(){
  const w=S.winner;
  const dp=document.getElementById('dec');
  dp.className='decision '+(w==='arm_a'?'a':w==='arm_b'?'b':S.target?'none':'waiting');
  dp.textContent=S.target?(w?'→ '+w.replace('_',' ').toUpperCase():'✕ NEITHER ARM'):'Waiting for target…';
  document.getElementById('rsn').textContent=S.reason;
  document.getElementById('ja').innerHTML=fmtJoints(S.ja);
  document.getElementById('jb').innerHTML=fmtJoints(S.jb);
}
function addLog(e){
  LOG.unshift(e); if(LOG.length>30)LOG.pop();
  const col=e.w==='arm_a'?'#44ff88':e.w==='arm_b'?'#4488ff':'#ff5555';
  document.getElementById('log').innerHTML=LOG.map(r=>
    `<div class="logrow" style="color:${r.w==='arm_a'?'#44ff88':r.w==='arm_b'?'#4488ff':'#ff5555'}">${r.t} ${r.w||'NONE'} &rarr; (${r.tgt.map(v=>v.toFixed(2)).join(',')})</div>`
  ).join('');
}
function conn(){
  const ws=new WebSocket(`ws://${location.hostname}:8765`);
  const el=document.getElementById('conn');
  ws.onopen=()=>{el.textContent='● live';el.style.color='#44ff88';};
  ws.onclose=()=>{el.textContent='○ disconnected';el.style.color='#ff5555';setTimeout(conn,2000);};
  ws.onmessage=ev=>{
    const m=JSON.parse(ev.data);
    if(m.type==='state'){S.ja=m.joints_a;S.jb=m.joints_b;}
    else if(m.type==='preview'){
      S.target=m.target;S.winner=m.winner;S.reason=m.reason;
      addLog({t:new Date().toLocaleTimeString(),w:m.winner,tgt:m.target});
    }
    draw();updUI();
  };
}
resize();conn();
setInterval(()=>{draw();},200);
</script>
</body>
</html>
"""


class _HTMLHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML.encode())

    def log_message(self, *_):
        pass


class WebTwin:
    def __init__(self):
        self._clients: set = set()
        self._lock = threading.Lock()
        self._state: dict = {"joints_a": None, "joints_b": None}
        self._preview: dict | None = None

    def _run_http(self):
        srv = http.server.HTTPServer(("0.0.0.0", HTTP_PORT), _HTMLHandler)
        srv.serve_forever()

    def _run_cmd(self):
        """Receives preview commands from arbiter CLI on port 56323."""
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", CMD_PORT))
        srv.listen(4)
        srv.settimeout(0.5)
        while True:
            try:
                conn, _ = srv.accept()
            except TimeoutError:
                continue
            try:
                data = b""
                conn.settimeout(0.5)
                while b"\n" not in data:
                    chunk = conn.recv(1024)
                    if not chunk:
                        break
                    data += chunk
                row = json.loads(data.split(b"\n", 1)[0])
                if row.get("cmd") == "preview":
                    with self._lock:
                        self._preview = row
            except (OSError, ValueError):
                pass
            finally:
                try:
                    conn.close()
                except OSError:
                    pass

    async def _ws_handler(self, websocket):
        with self._lock:
            self._clients.add(websocket)
        try:
            await websocket.wait_closed()
        finally:
            with self._lock:
                self._clients.discard(websocket)

    async def _broadcast_loop(self, srv_a: KinovaServer, srv_b: KinovaServer):
        while True:
            await asyncio.sleep(0.1)
            with self._lock:
                clients = set(self._clients)
                preview = self._preview
                self._preview = None

            # Collect joint state from servers
            ja, ra, _, _, _ = srv_a.snapshot()
            jb, rb, _, _, _ = srv_b.snapshot()
            now = time.monotonic()
            if ja and now - ra <= STALE_S:
                with self._lock:
                    self._state["joints_a"] = ja
            if jb and now - rb <= STALE_S:
                with self._lock:
                    self._state["joints_b"] = jb

            with self._lock:
                state_snap = dict(self._state)

            if not clients:
                continue

            msgs = []
            msgs.append(json.dumps({"type": "state", "joints_a": state_snap["joints_a"],
                                     "joints_b": state_snap["joints_b"]}))
            if preview:
                msgs.append(json.dumps({"type": "preview", "target": preview["target"],
                                         "winner": preview.get("winner"),
                                         "reason": preview.get("reason", "")}))

            dead = set()
            for ws in clients:
                for msg in msgs:
                    try:
                        await ws.send(msg)
                    except websockets.exceptions.ConnectionClosed:
                        dead.add(ws)
                        break
            with self._lock:
                self._clients -= dead

    async def _run_ws(self, srv_a: KinovaServer, srv_b: KinovaServer):
        async with websockets.serve(self._ws_handler, "0.0.0.0", WS_PORT):
            await self._broadcast_loop(srv_a, srv_b)

    def run(self):
        print(f"[SIMULATED] Kinova web twin starting")
        print(f"  Open: http://localhost:{HTTP_PORT}")
        print(f"  Arm A bridge: port 56321")
        print(f"  Arm B bridge: port 56322")
        print(f"  CLI preview:  port {CMD_PORT}")
        print("  SIMULATED MOTION - no real arms connected")

        threading.Thread(target=self._run_http, daemon=True).start()
        threading.Thread(target=self._run_cmd, daemon=True).start()

        with KinovaServer("arm_a", 56321) as srv_a, KinovaServer("arm_b", 56322) as srv_b:
            asyncio.run(self._run_ws(srv_a, srv_b))


def main():
    WebTwin().run()


if __name__ == "__main__":
    main()
