"""MuJoCo digital twin. Renders two Gen3 lite arms, streams MJPEG to browser.
SIMULATED MOTION.

Offscreen MuJoCo render (no mjpython needed). Streams to browser as MJPEG.
WebSocket pushes decision overlay. All else unchanged.

Ports: 56321 arm_a | 56322 arm_b | 56323 preview cmd | 8080 browser | 8765 ws

Usage:  uv run python -m sim.mujoco_twin
        Open http://localhost:8080
"""
from __future__ import annotations

import io
import json
import math
import socket
import threading
import time
from pathlib import Path

import mujoco
import numpy as np

from kinova.transport import KinovaServer, JOINT_KEYS

STALE_S = 0.5
URDF = Path("models/kortex_description/robots/gen3_lite_local.urdf")
W, H = 640, 360

WINNER_RGBA = {
    "arm_a": [0.1, 0.9, 0.2, 0.9],
    "arm_b": [0.1, 0.4, 0.9, 0.9],
    None:    [0.9, 0.1, 0.1, 0.9],
}

HTML = """
<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Kinova Twin [SIMULATED]</title>
<style>
body{margin:0;background:#0a0a0f;color:#e0e0e0;font-family:monospace;display:flex;height:100vh}
#left{flex:1;display:flex;flex-direction:column}
#bar{padding:5px 10px;background:#100a00;font-size:.78em;display:flex;gap:10px;align-items:center}
.badge{background:#332200;color:#ffaa00;padding:1px 6px;border-radius:2px;font-size:.7em}
#stream{flex:1;object-fit:contain;width:100%;background:#000}
#right{width:280px;background:#111;padding:12px;overflow-y:auto;display:flex;flex-direction:column;gap:10px}
.dec{font-size:1.2em;font-weight:bold;padding:9px;border-radius:3px}
.a{background:#0a2a18;color:#44ff88;border-left:4px solid #44ff88}
.b{background:#0a1428;color:#4488ff;border-left:4px solid #4488ff}
.none{background:#2a0a0a;color:#ff5555;border-left:4px solid #ff5555}
.w{background:#1a1a1a;color:#888;border-left:4px solid #444}
.lbl{font-size:.68em;color:#666;text-transform:uppercase;letter-spacing:1px;margin-bottom:2px}
.ab{padding:7px;border-radius:3px}
.aa{border-left:3px solid #44ff88}.ab2{border-left:3px solid #4488ff}
.jr{display:flex;justify-content:space-between;font-size:.76em;padding:1px 0;color:#bbb}
.lr{font-size:.7em;padding:3px 0;border-bottom:1px solid #1a1a1a}
#cs{margin-left:auto}
</style></head><body>
<div id="left">
  <div id="bar">
    <b style="color:#ffaa00">KINOVA DUAL-ARM TWIN</b>
    <span class="badge">SIMULATED MOTION</span>
    <span class="badge">ARM B POSE ASSUMED</span>
    <span class="badge">ENVELOPE APPROXIMATE</span>
    <span id="cs" style="color:#666">&#9679; connecting</span>
  </div>
  <img id="stream" src="/stream">
</div>
<div id="right">
  <div><div class="lbl">Decision</div><div id="dec" class="dec w">Waiting&hellip;</div></div>
  <div><div class="lbl">Reason</div><div id="rsn" style="font-size:.78em;color:#aaa">--</div></div>
  <div class="ab aa"><div class="lbl">Arm A <span class="badge">SIM</span></div><div id="ja">--</div></div>
  <div class="ab ab2"><div class="lbl">Arm B <span class="badge">SIM&middot;ASSUMED</span></div><div id="jb">--</div></div>
  <div><div class="lbl">Log</div><div id="log"></div></div>
</div>
<script>
const LOG=[];
let S={ja:null,jb:null,winner:null,reason:'--'};
function fmt(j){return j?Object.entries(j).map(([k,v])=>`<div class="jr"><span>${k}</span><span>${(+v).toFixed(1)}&deg;</span></div>`).join(''):'<span style="color:#444">no data</span>';}
function upd(){
  const w=S.winner;
  const d=document.getElementById('dec');
  d.className='dec '+(w==='arm_a'?'a':w==='arm_b'?'b':S.gotTarget?'none':'w');
  d.textContent=S.gotTarget?(w?'→ '+w.replace('_',' ').toUpperCase():'✕ NEITHER'):'Waiting…';
  document.getElementById('rsn').textContent=S.reason;
  document.getElementById('ja').innerHTML=fmt(S.ja);
  document.getElementById('jb').innerHTML=fmt(S.jb);
}
function conn(){
  const ws=new WebSocket(`ws://${location.hostname}:8765`);
  const cs=document.getElementById('cs');
  ws.onopen=()=>{cs.textContent='● live';cs.style.color='#44ff88';};
  ws.onclose=()=>{cs.textContent='○ off';cs.style.color='#ff5555';setTimeout(conn,2000);};
  ws.onmessage=ev=>{
    const m=JSON.parse(ev.data);
    if(m.type==='state'){S.ja=m.ja;S.jb=m.jb;}
    else if(m.type==='preview'){
      S.winner=m.winner;S.reason=m.reason;S.gotTarget=true;
      const col=m.winner==='arm_a'?'#44ff88':m.winner==='arm_b'?'#4488ff':'#ff5555';
      LOG.unshift({t:new Date().toLocaleTimeString(),w:m.winner,tgt:m.target,col});
      if(LOG.length>25)LOG.pop();
      document.getElementById('log').innerHTML=LOG.map(r=>`<div class="lr" style="color:${r.col}">${r.t} ${r.w||'NONE'} (${r.tgt.map(v=>v.toFixed(2)).join(',')})</div>`).join('');
    }
    upd();
  };
}
conn();
</script></body></html>
"""


def _build_scene() -> mujoco.MjModel:
    import os
    scene = mujoco.MjSpec()
    scene.option.gravity = [0, 0, -9.81]
    # Lighting
    for pos in [[0.4, 0.5, 2.0], [0.4, -0.5, 2.0]]:
        lt = scene.worldbody.add_light()
        lt.pos = pos; lt.dir = [0, 0, -1]; lt.diffuse = [0.6, 0.6, 0.6]
    # Ground
    gnd = scene.worldbody.add_geom()
    gnd.type = mujoco.mjtGeom.mjGEOM_PLANE
    gnd.size = [5.0, 5.0, 0.1]; gnd.rgba = [0.25, 0.25, 0.28, 1.0]
    # Shared zone marker
    sz = scene.worldbody.add_body(); sz.name = "shared_zone"; sz.pos = [0.40, 0.0, 0.001]
    szg = sz.add_geom(); szg.type = mujoco.mjtGeom.mjGEOM_BOX
    szg.size = [0.30, 0.45, 0.001]; szg.rgba = [1.0, 0.7, 0.0, 0.3]
    szg.contype = 0; szg.conaffinity = 0
    # Load arms from URDF
    orig = os.getcwd(); os.chdir(URDF.parent)
    ra = mujoco.MjSpec.from_file(URDF.name)
    rb = mujoco.MjSpec.from_file(URDF.name)
    fa = scene.worldbody.add_frame(); fa.pos = [0.0, 0.0, 0.0]
    scene.attach(ra, prefix="a_", frame=fa)
    fb = scene.worldbody.add_frame(); fb.pos = [0.80, 0.0, 0.0]; fb.quat = [0, 0, 0, 1]
    scene.attach(rb, prefix="b_", frame=fb)
    # Target sphere (mocap)
    tb = scene.worldbody.add_body(); tb.name = "target"; tb.mocap = True; tb.pos = [0, 0, -5]
    tg = tb.add_geom(); tg.type = mujoco.mjtGeom.mjGEOM_SPHERE
    tg.size = [0.045, 0, 0]; tg.rgba = [0.2, 1.0, 0.3, 0.9]; tg.contype = 0; tg.conaffinity = 0
    model = scene.compile()
    os.chdir(orig)
    return model


def _jnt_indices(model: mujoco.MjModel, prefix: str) -> list[int]:
    out = []
    for k in JOINT_KEYS:
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, f"{prefix}{k}")
        if jid < 0:
            raise ValueError(f"joint not found: {prefix}{k}")
        out.append(model.jnt_qposadr[jid])
    return out


def _jpeg(pixels: np.ndarray) -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray(pixels).save(buf, format="JPEG", quality=75)
    return buf.getvalue()


class MujocoTwin:
    def __init__(self):
        self._frame_lock = threading.Lock()
        self._latest_frame: bytes | None = None
        self._ws_clients: set = set()
        self._ws_lock = threading.Lock()
        self._state: dict = {"ja": None, "jb": None}
        self._preview: dict | None = None
        self._preview_lock = threading.Lock()

    def _serve_http(self):
        import http.server
        twin = self
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/stream":
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                    self.end_headers()
                    try:
                        while True:
                            with twin._frame_lock:
                                frame = twin._latest_frame
                            if frame:
                                self.wfile.write(
                                    b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
                                )
                            time.sleep(1/30)
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                else:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(HTML.encode())
            def log_message(self, *_): pass
        http.server.HTTPServer(("0.0.0.0", 8080), H).serve_forever()

    def _serve_cmd(self):
        srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", 56323)); srv.listen(4); srv.settimeout(0.5)
        while True:
            try:
                conn, _ = srv.accept()
            except TimeoutError:
                continue
            try:
                data = b""
                conn.settimeout(0.5)
                while b"\n" not in data:
                    c = conn.recv(1024)
                    if not c: break
                    data += c
                row = json.loads(data.split(b"\n", 1)[0])
                if row.get("cmd") == "preview":
                    with self._preview_lock:
                        self._preview = row; self._preview["new"] = True
            except (OSError, ValueError): pass
            finally:
                try: conn.close()
                except OSError: pass

    def _serve_ws(self):
        import asyncio, websockets
        async def handler(ws):
            with self._ws_lock: self._ws_clients.add(ws)
            try: await ws.wait_closed()
            finally:
                with self._ws_lock: self._ws_clients.discard(ws)
        async def broadcast():
            while True:
                await asyncio.sleep(0.1)
                with self._ws_lock: clients = set(self._ws_clients)
                with self._preview_lock: prev = self._preview; self._preview = None if self._preview and self._preview.get("new") else self._preview
                if not clients: continue
                msgs = [json.dumps({"type": "state", "ja": self._state["ja"], "jb": self._state["jb"]})]
                if prev and prev.get("new"):
                    msgs.append(json.dumps({"type": "preview", "winner": prev.get("winner"),
                                             "reason": prev.get("reason", ""), "target": prev.get("target", [])}))
                    with self._preview_lock:
                        if self._preview: self._preview["new"] = False
                dead = set()
                for ws in clients:
                    for m in msgs:
                        try: await ws.send(m)
                        except: dead.add(ws); break
                with self._ws_lock: self._ws_clients -= dead
        async def main():
            async with websockets.serve(handler, "0.0.0.0", 8765):
                await broadcast()
        asyncio.run(main())

    def run(self):
        print("[SIMULATED] Building MuJoCo scene (loads real Gen3 lite URDF)...")
        model = _build_scene()
        data = mujoco.MjData(model)
        idx_a = _jnt_indices(model, "a_")
        idx_b = _jnt_indices(model, "b_")
        target_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "target")
        target_mid = model.body_mocapid[target_bid]
        target_gid = next(i for i in range(model.ngeom) if model.geom_bodyid[i] == target_bid)
        renderer = mujoco.Renderer(model, height=H, width=W)
        # Camera
        cam = mujoco.MjvCamera()
        cam.lookat = np.array([0.4, 0.0, 0.3])
        cam.distance = 2.2; cam.elevation = -22; cam.azimuth = 155
        print(f"[SIMULATED] Scene OK: nq={model.nq} njnt={model.njnt}")
        print("[SIMULATED] Open: http://localhost:8080")
        print("[SIMULATED] SIMULATED MOTION - ARM B POSE ASSUMED")
        threading.Thread(target=self._serve_http, daemon=True).start()
        threading.Thread(target=self._serve_cmd, daemon=True).start()
        threading.Thread(target=self._serve_ws, daemon=True).start()
        with KinovaServer("arm_a", 56321) as srv_a, KinovaServer("arm_b", 56322) as srv_b:
            while True:
                tick = time.monotonic()
                # Update joints
                ja, ra, _, _, _ = srv_a.snapshot()
                jb, rb, _, _, _ = srv_b.snapshot()
                now = time.monotonic()
                if ja and now - ra <= STALE_S:
                    for qi, k in zip(idx_a, JOINT_KEYS): data.qpos[qi] = math.radians(ja[k])
                    self._state["ja"] = ja
                if jb and now - rb <= STALE_S:
                    for qi, k in zip(idx_b, JOINT_KEYS): data.qpos[qi] = math.radians(jb[k])
                    self._state["jb"] = jb
                # Handle preview
                with self._preview_lock:
                    prev = self._preview
                if prev and prev.get("new"):
                    tx, ty, tz = prev["target"]
                    rgba = WINNER_RGBA.get(prev.get("winner"), WINNER_RGBA[None])
                    data.mocap_pos[target_mid] = [tx, ty, tz]
                    model.geom_rgba[target_gid] = rgba
                    with self._preview_lock: self._preview["new"] = False
                    print(f"[SIMULATED] Preview: ({tx:.2f},{ty:.2f},{tz:.2f}) -> {prev.get('winner')}")
                mujoco.mj_forward(model, data)
                renderer.update_scene(data, camera=cam)
                pixels = renderer.render()
                with self._frame_lock:
                    self._latest_frame = _jpeg(pixels)
                elapsed = time.monotonic() - tick
                time.sleep(max(0.0, 1/30 - elapsed))


def main():
    MujocoTwin().run()


if __name__ == "__main__":
    main()
