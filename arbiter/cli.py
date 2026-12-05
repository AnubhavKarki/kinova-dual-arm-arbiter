"""Operator CLI: type a target, get a decision, preview in twin. SIMULATED.

Usage:
  uv run python -m arbiter.cli [--config config/robots.yaml] [--cmd-host 127.0.0.1] [--cmd-port 56323]
"""

from __future__ import annotations

import argparse
import json
import socket
import time
from pathlib import Path

from arbiter.arbiter import decide_from_config, load_config
from log.mcap_logger import McapLogger


COLOUR = {
    "arm_a": "\033[92m",   # green
    "arm_b": "\033[94m",   # blue
    None:    "\033[91m",   # red
}
RESET = "\033[0m"


def _send_preview(host: str, port: int, target: tuple, result) -> None:
    """Fire-and-forget preview command to the twin scene."""
    try:
        with socket.create_connection((host, port), timeout=1.0) as s:
            msg = json.dumps({
                "cmd": "preview",
                "target": list(target),
                "winner": result.winner,
                "reason": result.reason,
            }).encode() + b"\n"
            s.sendall(msg)
    except OSError:
        print("  [preview] twin not reachable - decision shown in terminal only")


def run(config_path: str, cmd_host: str, cmd_port: int, log_path: str) -> None:
    cfg = load_config(config_path)
    robots = cfg["robots"]
    arm_a = robots["arm_a"]
    arm_b = robots["arm_b"]
    zone = cfg["shared_zone"]

    print("\n=== Kinova Two-Arm Arbiter (SIMULATED) ===")
    print(f"Arm A: ({arm_a['base_pose']['x']:.2f}, {arm_a['base_pose']['y']:.2f}) "
          f"reach {arm_a['reach']['min_radius']}-{arm_a['reach']['max_radius']} m")
    print(f"Arm B: ({arm_b['base_pose']['x']:.2f}, {arm_b['base_pose']['y']:.2f}) [ASSUMED] "
          f"reach {arm_b['reach']['min_radius']}-{arm_b['reach']['max_radius']} m")
    print(f"Shared zone: x=[{zone['x_min']},{zone['x_max']}] y=[{zone['y_min']},{zone['y_max']}]")
    print("Envelope check is APPROXIMATE. IK not checked (Kortex API unavailable).")
    print()

    with McapLogger(log_path) as log:
        while True:
            try:
                raw = input("Target x y z (or 'q' to quit): ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if raw.lower() in {"q", "quit", "exit"}:
                break
            parts = raw.split()
            if len(parts) != 3:
                print("  Enter three numbers: e.g.  0.3 0.0 0.5")
                continue
            try:
                target = tuple(float(p) for p in parts)
            except ValueError:
                print("  Not numbers.")
                continue

            result = decide_from_config(target, config_path)
            colour = COLOUR.get(result.winner, RESET)
            print(f"  {colour}Winner: {result.winner}{RESET}")
            print(f"  Reason: {result.reason}")
            if result.candidates:
                print(f"  Candidates: {result.candidates}")

            # Log to MCAP
            log.log_decision(target, result.winner, result.reason, result.candidates)

            # Send preview to twin
            _send_preview(cmd_host, cmd_port, target, result)

    print("\nLog written.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default="config/robots.yaml")
    p.add_argument("--cmd-host", default="127.0.0.1")
    p.add_argument("--cmd-port", type=int, default=56323)
    p.add_argument("--log", default="outputs/arbiter.mcap")
    args = p.parse_args()
    run(args.config, args.cmd_host, args.cmd_port, args.log)


if __name__ == "__main__":
    main()
