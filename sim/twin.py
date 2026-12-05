"""Two-arm Gen3 lite digital twin. SIMULATED MOTION.

Loads two Gen3 lite USD models. Mirrors joint angles from two KinovaServers.
Accepts preview commands on a third port and places a coloured sphere at the target.
All motion is SIMULATED. Arm B base pose is ASSUMED.
"""
from __future__ import annotations

import antioch

from kinova.transport import KinovaServer, JOINT_KEYS

DT = 1 / 60
STALE_S = 0.5

# USD asset path after URDF->USD conversion and upload.
# Replace with actual Alloy asset path once uploaded.
GEN3_LITE_ASSET = "robots/gen3-lite"  # TODO: upload USD and confirm path


@antioch.scenario(
    tags=["kinova", "twin"],
    config=antioch.SimulationConfig(physics_dt=DT, render_dt=DT),
)
def kinova_twin(
    run: antioch.ScenarioRun,
    port_a: int = antioch.param(56321, ge=1024, le=65535),
    port_b: int = antioch.param(56322, ge=1024, le=65535),
    cmd_port: int = antioch.param(56323, ge=1024, le=65535),
    max_seconds: float = antioch.param(600.0, ge=5, le=3600),
    stale_seconds: float = antioch.param(0.5, ge=0.1, le=2.0),
) -> None:
    import json
    import math
    import socket
    import threading
    import time

    import numpy as np
    from isaacsim.core.experimental.prims import Articulation
    from isaacsim.core.utils.rotations import euler_angles_to_quat
    from isaacsim.core.utils.stage import add_reference_to_stage
    from pxr import Gf, UsdGeom, UsdLux, UsdPhysics, Usd

    world = antioch.world()
    stage = antioch.stage()
    world.scene.add_ground_plane()
    UsdLux.DomeLight.Define(stage, "/World/Light").CreateIntensityAttr(1200)

    logger = antioch.Logger("twin")
    logger.info("SIMULATED MOTION - no real arms connected")

    # --- Load Gen3 lite USDs ---
    # Arm A at origin, Arm B at x=0.80 facing back (ASSUMED pose)
    arm_configs = [
        {"prim": "/World/arm_a", "pos": np.array([0.0, 0.0, 0.0]), "yaw_deg": 0.0,   "robot_id": "arm_a", "port": port_a},
        {"prim": "/World/arm_b", "pos": np.array([0.80, 0.0, 0.0]), "yaw_deg": 180.0, "robot_id": "arm_b", "port": port_b},
    ]
    for ac in arm_configs:
        try:
            antioch.load_asset(GEN3_LITE_ASSET, prim_path=ac["prim"])
        except Exception:
            # Fallback: load from synced USD path if asset not yet uploaded
            usd_path = "/workspace/project/models/gen3_lite/gen3_lite.usd"
            add_reference_to_stage(usd_path=usd_path, prim_path=ac["prim"])
        prim = stage.GetPrimAtPath(ac["prim"])
        xf = UsdGeom.XformCommonAPI(prim)
        yaw_rad = math.radians(ac["yaw_deg"])
        xf.SetTranslate(Gf.Vec3d(*ac["pos"].tolist()))
        xf.SetRotate(Gf.Vec3f(0, 0, ac["yaw_deg"]), UsdGeom.XformCommonAPI.RotationOrderXYZ)

    world.reset()

    # Find articulation roots
    arms: list[Articulation] = []
    for ac in arm_configs:
        roots = [
            str(p.GetPath())
            for p in Usd.PrimRange(stage.GetPrimAtPath(ac["prim"]))
            if p.HasAPI(UsdPhysics.ArticulationRootAPI)
        ]
        if len(roots) != 1:
            raise ValueError(f"{ac['prim']}: expected 1 articulation root, found {roots}")
        arms.append(Articulation(roots[0]))

    def dof_map(articulation: Articulation) -> list[int]:
        names = list(articulation.dof_names)
        return [names.index(k) for k in JOINT_KEYS]

    dof_indices_list = [dof_map(a) for a in arms]

    # --- Target preview sphere ---
    sphere_prim_path = "/World/target_sphere"
    sphere = UsdGeom.Sphere.Define(stage, sphere_prim_path)
    sphere.GetRadiusAttr().Set(0.03)
    sphere.GetPrim().GetAttribute("visibility").Set("invisible")

    # --- Command server for preview ---
    preview_lock = threading.Lock()
    preview_cmd: dict | None = None

    def _cmd_server():
        nonlocal preview_cmd
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", cmd_port))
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
                    with preview_lock:
                        preview_cmd = row
            except (OSError, ValueError):
                pass
            finally:
                conn.close()

    cmd_thread = threading.Thread(target=_cmd_server, daemon=True)
    cmd_thread.start()

    WINNER_COLOUR = {
        "arm_a": Gf.Vec3f(0.1, 0.9, 0.2),   # green
        "arm_b": Gf.Vec3f(0.1, 0.4, 0.9),   # blue
        None:    Gf.Vec3f(0.9, 0.1, 0.1),   # red
    }

    # --- Main loop ---
    with KinovaServer("arm_a", port_a) as srv_a, KinovaServer("arm_b", port_b) as srv_b:
        logger.info(f"Kinova twin ready. arm_a port={port_a} arm_b port={port_b} cmd port={cmd_port}")
        servers = [srv_a, srv_b]
        start = time.monotonic()
        ticks = 0

        while time.monotonic() - start < max_seconds:
            tick_start = time.monotonic()
            run.raise_if_cancelled()

            for i, (srv, arm, indices) in enumerate(zip(servers, arms, dof_indices_list)):
                joints, received_at, _, _, _ = srv.snapshot()
                fresh = joints is not None and time.monotonic() - received_at <= stale_seconds
                if fresh:
                    targets_deg = [joints[k] for k in JOINT_KEYS]
                    targets_rad = [math.radians(d) for d in targets_deg]
                    arm.set_dof_position_targets([targets_rad], dof_indices=indices)

            # Handle preview command
            with preview_lock:
                cmd = preview_cmd
                preview_cmd = None
            if cmd is not None:
                tx, ty, tz = cmd["target"]
                winner = cmd.get("winner")
                colour = WINNER_COLOUR.get(winner, WINNER_COLOUR[None])
                xf = UsdGeom.XformCommonAPI(sphere.GetPrim())
                xf.SetTranslate(Gf.Vec3d(tx, ty, tz))
                sphere.GetPrim().GetAttribute("primvars:displayColor").Set([colour])
                sphere.GetPrim().GetAttribute("visibility").Set("inherited")
                logger.info(f"Preview: target=({tx:.3f},{ty:.3f},{tz:.3f}) winner={winner}")

            world.step(render=True)
            ticks += 1
            time.sleep(max(0.0, DT - (time.monotonic() - tick_start)))

    run.add_results({
        "ticks": ticks,
        "frames_a": servers[0].frames if 'servers' in dir() else 0,
        "frames_b": servers[1].frames if 'servers' in dir() else 0,
        "note": "SIMULATED MOTION - no real Kinova arms connected",
    })
