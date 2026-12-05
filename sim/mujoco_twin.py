"""MuJoCo digital twin. Renders two Gen3 lite arms in a 3D window. SIMULATED MOTION.

Loads the real Gen3 lite URDF twice (from models/kortex_description/).
Mirrors joint angles from two KinovaServer streams.
Shows a coloured target sphere on arbiter preview command.

Ports:
  56321 - Arm A joint stream (alloy-kinova-v1)
  56322 - Arm B joint stream (alloy-kinova-v1)
  56323 - Preview commands from arbiter CLI

Usage:
  uv run python -m sim.mujoco_twin
"""
from __future__ import annotations

import json
import math
import socket
import threading
import time
from pathlib import Path

import mujoco
import mujoco.viewer
import numpy as np

from kinova.transport import KinovaServer, JOINT_KEYS

STALE_S = 0.5
URDF = Path("models/kortex_description/robots/gen3_lite_local.urdf")

WINNER_RGBA = {
    "arm_a": [0.1, 0.9, 0.2, 0.8],
    "arm_b": [0.1, 0.4, 0.9, 0.8],
    None:    [0.9, 0.1, 0.1, 0.8],
}


def _build_scene() -> mujoco.MjModel:
    """Compose two Gen3 lite arms + target sphere into one MuJoCo model."""
    scene = mujoco.MjSpec()
    scene.option.gravity = [0, 0, -9.81]

    # Lighting
    light = scene.worldbody.add_light()
    light.pos = [0.4, 0, 2.0]
    light.dir = [0, 0, -1]

    # Ground
    ground = scene.worldbody.add_geom()
    ground.type = mujoco.mjtGeom.mjGEOM_PLANE
    ground.size = [5.0, 5.0, 0.1]
    ground.rgba = [0.3, 0.3, 0.3, 1.0]

    # Shared zone marker (flat box on ground)
    sz = scene.worldbody.add_body()
    sz.name = "shared_zone"
    sz.pos = [0.40, 0.0, 0.001]
    szg = sz.add_geom()
    szg.type = mujoco.mjtGeom.mjGEOM_BOX
    szg.size = [0.30, 0.45, 0.001]
    szg.rgba = [1.0, 0.7, 0.0, 0.25]
    szg.contype = 0
    szg.conaffinity = 0

    # Load robot models from URDF (must be in correct CWD for relative mesh paths)
    import os
    orig_dir = os.getcwd()
    os.chdir(URDF.parent)
    robot_a = mujoco.MjSpec.from_file(URDF.name)
    robot_b = mujoco.MjSpec.from_file(URDF.name)

    # Arm A: origin, yaw 0
    fa = scene.worldbody.add_frame()
    fa.pos = [0.0, 0.0, 0.0]
    scene.attach(robot_a, prefix="a_", frame=fa)

    # Arm B: x=0.80, yaw=pi (ASSUMED pose)
    fb = scene.worldbody.add_frame()
    fb.pos = [0.80, 0.0, 0.0]
    fb.quat = [0.0, 0.0, 0.0, 1.0]  # 180 deg around Z
    scene.attach(robot_b, prefix="b_", frame=fb)

    # Target sphere (mocap body - moves without physics)
    tb = scene.worldbody.add_body()
    tb.name = "target"
    tb.mocap = True
    tb.pos = [0.0, 0.0, -5.0]  # start hidden below ground
    tg = tb.add_geom()
    tg.type = mujoco.mjtGeom.mjGEOM_SPHERE
    tg.size = [0.04, 0, 0]
    tg.rgba = [0.2, 1.0, 0.3, 0.8]
    tg.contype = 0
    tg.conaffinity = 0

    # Compile while cwd is the mesh directory so relative paths resolve
    model = scene.compile()
    os.chdir(orig_dir)
    return model


def _joint_qpos_indices(model: mujoco.MjModel, prefix: str) -> list[int]:
    """Return qpos indices for joint_1..joint_6 of one arm."""
    indices = []
    for k in JOINT_KEYS:
        name = f"{prefix}{k}"
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
        if jid < 0:
            raise ValueError(f"Joint not found in model: {name}")
        indices.append(model.jnt_qposadr[jid])
    return indices


def _run_cmd_server(port: int, preview_state: dict, lock: threading.Lock) -> None:
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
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
                with lock:
                    preview_state.update(row)
                    preview_state["new"] = True
        except (OSError, ValueError):
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass


def run() -> None:
    print("[SIMULATED] Building two-arm MuJoCo scene...")
    model = _build_scene()
    data = mujoco.MjData(model)

    # Indices into qpos for each arm's 6 joints
    idx_a = _joint_qpos_indices(model, "a_")
    idx_b = _joint_qpos_indices(model, "b_")

    # Mocap body index for target sphere
    target_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "target")
    target_mid = model.body_mocapid[target_bid]

    print(f"[SIMULATED] Scene OK: nq={model.nq} njnt={model.njnt} nbody={model.nbody}")
    print(f"[SIMULATED] Arm A ports 56321 | Arm B port 56322 | CMD port 56323")
    print("[SIMULATED] SIMULATED MOTION - no real arms connected")
    print("[SIMULATED] ARM B POSE ASSUMED (0.80 m, yaw=pi)")

    preview_state: dict = {"new": False}
    preview_lock = threading.Lock()

    threading.Thread(
        target=_run_cmd_server, args=(56323, preview_state, preview_lock), daemon=True
    ).start()

    with KinovaServer("arm_a", 56321) as srv_a, \
         KinovaServer("arm_b", 56322) as srv_b, \
         mujoco.viewer.launch_passive(model, data) as viewer:

        # Set camera to look at workspace
        viewer.cam.lookat = [0.4, 0.0, 0.3]
        viewer.cam.distance = 2.2
        viewer.cam.elevation = -25
        viewer.cam.azimuth = 160

        print("[SIMULATED] Viewer open. Run arbiter CLI in another terminal.")

        while viewer.is_running():
            tick = time.monotonic()

            # Update arm A joints
            ja, ra, _, _, _ = srv_a.snapshot()
            if ja and tick - ra <= STALE_S:
                for qi, key in zip(idx_a, JOINT_KEYS):
                    data.qpos[qi] = math.radians(ja[key])

            # Update arm B joints
            jb, rb, _, _, _ = srv_b.snapshot()
            if jb and tick - rb <= STALE_S:
                for qi, key in zip(idx_b, JOINT_KEYS):
                    data.qpos[qi] = math.radians(jb[key])

            # Handle preview command
            with preview_lock:
                if preview_state.get("new"):
                    tx, ty, tz = preview_state["target"]
                    winner = preview_state.get("winner")
                    rgba = WINNER_RGBA.get(winner, WINNER_RGBA[None])
                    # Move target sphere
                    data.mocap_pos[target_mid] = [tx, ty, tz]
                    # Recolour geom - find target's geom and update rgba in model
                    for gid in range(model.ngeom):
                        if model.geom_bodyid[gid] == target_bid:
                            model.geom_rgba[gid] = rgba
                            break
                    preview_state["new"] = False
                    print(f"[SIMULATED] Preview: ({tx:.3f},{ty:.3f},{tz:.3f}) -> {winner}")

            mujoco.mj_forward(model, data)
            viewer.sync()
            time.sleep(max(0.0, 1/60 - (time.monotonic() - tick)))


def main() -> None:
    run()


if __name__ == "__main__":
    main()
