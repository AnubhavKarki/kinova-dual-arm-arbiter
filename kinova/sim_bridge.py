"""SIMULATED Kinova bridge. Generates synthetic joint angles. No real hardware.

Labelled SIMULATED throughout. Streams to the Antioch twin via TCP tunnel.
Protocol: alloy-kinova-v1 (kinova/transport.py).

Usage:
  uv run python -m kinova.sim_bridge --arm arm_a --host 127.0.0.1 --port 56321
  uv run python -m kinova.sim_bridge --arm arm_b --host 127.0.0.1 --port 56322
"""

from __future__ import annotations

import argparse
import json
import math
import socket
import time

from kinova.transport import JOINT_KEYS, PROTOCOL

HZ = 30
STALE_S = 0.5

# Home position (degrees). Gen3 lite retracted upright.
HOME_DEG = {"joint_1": 0.0, "joint_2": -15.0, "joint_3": 180.0,
            "joint_4": -90.0, "joint_5": 0.0, "joint_6": 90.0}


def _connect(host: str, port: int, robot_id: str, timeout: float = 60.0) -> socket.socket:
    deadline = time.monotonic() + timeout
    header = json.dumps({"protocol": PROTOCOL, "robot_id": robot_id,
                         "source": "simulated"}).encode() + b"\n"
    while time.monotonic() < deadline:
        sock = socket.socket()
        try:
            sock.settimeout(2.0)
            sock.connect((host, port))
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.sendall(header)
            reply = b""
            while b"\n" not in reply:
                chunk = sock.recv(256)
                if not chunk:
                    raise OSError("connection closed before ack")
                reply += chunk
            if not json.loads(reply.split(b"\n", 1)[0]).get("ack"):
                raise OSError("ack not true")
            print(f"[SIMULATED] {robot_id} connected to {host}:{port}")
            return sock
        except (OSError, ValueError):
            sock.close()
            time.sleep(0.25)
    raise TimeoutError(f"No ack from {host}:{port} within {timeout}s")


def _make_joints(t: float, arm: str) -> dict[str, float]:
    """SIMULATED: sinusoidal breathing motion around home pose."""
    phase = 0.0 if arm == "arm_a" else math.pi
    swing = 15.0 * math.sin(0.3 * t + phase)
    return {
        "joint_1": HOME_DEG["joint_1"] + swing,
        "joint_2": HOME_DEG["joint_2"],
        "joint_3": HOME_DEG["joint_3"],
        "joint_4": HOME_DEG["joint_4"],
        "joint_5": HOME_DEG["joint_5"],
        "joint_6": HOME_DEG["joint_6"],
    }


def run(arm: str, host: str, port: int) -> None:
    print(f"[SIMULATED] Starting bridge for {arm} -> {host}:{port}")
    sock = _connect(host, port, arm)
    seq = 0
    start = time.monotonic()
    try:
        while True:
            tick = time.monotonic()
            joints = _make_joints(tick - start, arm)
            frame = json.dumps({"seq": seq, **joints}).encode() + b"\n"
            sock.sendall(frame)
            seq += 1
            time.sleep(max(0.0, 1.0 / HZ - (time.monotonic() - tick)))
    except (KeyboardInterrupt, BrokenPipeError):
        print(f"[SIMULATED] {arm} bridge stopped")
    finally:
        sock.close()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arm", required=True, choices=["arm_a", "arm_b"])
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, required=True)
    args = p.parse_args()
    run(args.arm, args.host, args.port)


if __name__ == "__main__":
    main()
