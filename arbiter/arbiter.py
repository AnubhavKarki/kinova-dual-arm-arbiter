"""Reach-aware arbiter. Pure functions, no I/O. All results labelled APPROXIMATE."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ArbiterResult:
    winner: str | None          # robot_id or None
    reason: str
    candidates: list[str] = field(default_factory=list)


def load_config(path: str | Path = "config/robots.yaml") -> dict[str, Any]:
    with open(path) as f:
        return yaml.safe_load(f)


def _to_local(target_world: tuple[float, float, float], pose: dict) -> tuple[float, float, float]:
    """World (x,y,z) -> arm base frame (x,y,z). Yaw only, no pitch/roll."""
    dx = target_world[0] - pose["x"]
    dy = target_world[1] - pose["y"]
    yaw = pose["yaw"]
    lx = dx * math.cos(yaw) + dy * math.sin(yaw)
    ly = -dx * math.sin(yaw) + dy * math.cos(yaw)
    return lx, ly, target_world[2]


def in_envelope(target_world: tuple[float, float, float], robot: dict) -> bool:
    """APPROXIMATE: cylindrical annulus with z limits. Not the true kinematic workspace."""
    lx, ly, lz = _to_local(target_world, robot["base_pose"])
    r = math.hypot(lx, ly)
    env = robot["reach"]
    return (
        env["min_radius"] <= r <= env["max_radius"]
        and env["min_z"] <= lz <= env["max_z"]
    )


def _base_dist(target_world: tuple[float, float, float], robot: dict) -> float:
    pose = robot["base_pose"]
    return math.hypot(target_world[0] - pose["x"], target_world[1] - pose["y"])


def decide(target: tuple[float, float, float], arm_a: dict, arm_b: dict) -> ArbiterResult:
    """Arbiter decision. APPROXIMATE envelope. IK not checked (Kortex API not present)."""
    can_a = in_envelope(target, arm_a)
    can_b = in_envelope(target, arm_b)
    id_a = arm_a["robot_id"]
    id_b = arm_b["robot_id"]
    candidates = ([id_a] if can_a else []) + ([id_b] if can_b else [])

    if not can_a and not can_b:
        return ArbiterResult(
            None,
            "Target outside both reach envelopes (APPROXIMATE)",
            [],
        )
    if can_a and not can_b:
        return ArbiterResult(id_a, f"Only {id_a} envelope covers target (APPROXIMATE)", [id_a])
    if can_b and not can_a:
        return ArbiterResult(id_b, f"Only {id_b} envelope covers target (APPROXIMATE)", [id_b])

    da = _base_dist(target, arm_a)
    db = _base_dist(target, arm_b)
    if da <= db:
        return ArbiterResult(
            id_a,
            f"Both in envelope; {id_a} nearer base ({da:.3f} m vs {db:.3f} m) (APPROXIMATE)",
            candidates,
        )
    return ArbiterResult(
        id_b,
        f"Both in envelope; {id_b} nearer base ({db:.3f} m vs {da:.3f} m) (APPROXIMATE)",
        candidates,
    )


def decide_from_config(
    target: tuple[float, float, float], config_path: str | Path = "config/robots.yaml"
) -> ArbiterResult:
    cfg = load_config(config_path)
    robots = cfg["robots"]
    return decide(target, robots["arm_a"], robots["arm_b"])
