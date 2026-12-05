"""Unit tests for arbiter pure functions. No I/O, no hardware."""

import math
import pytest
from arbiter.arbiter import decide, in_envelope

# Arm A: origin, yaw 0. Arm B: x=0.80, yaw=pi (faces A).
# Reach: 0.15..0.90 m radius, z 0.05..1.10 m.

ARM_A = {
    "robot_id": "arm_a",
    "base_pose": {"x": 0.0, "y": 0.0, "yaw": 0.0},
    "reach": {"min_radius": 0.15, "max_radius": 0.90, "min_z": 0.05, "max_z": 1.10},
}
ARM_B = {
    "robot_id": "arm_b",
    "base_pose": {"x": 0.80, "y": 0.0, "yaw": math.pi},
    "reach": {"min_radius": 0.15, "max_radius": 0.90, "min_z": 0.05, "max_z": 1.10},
}


# --- in_envelope ---

def test_in_envelope_a_centre():
    assert in_envelope((0.4, 0.0, 0.5), ARM_A)

def test_in_envelope_too_close():
    assert not in_envelope((0.05, 0.0, 0.5), ARM_A)

def test_in_envelope_too_far():
    assert not in_envelope((1.0, 0.0, 0.5), ARM_A)

def test_in_envelope_z_too_high():
    assert not in_envelope((0.4, 0.0, 1.2), ARM_A)

def test_in_envelope_z_too_low():
    assert not in_envelope((0.4, 0.0, 0.01), ARM_A)

def test_in_envelope_b_local_frame():
    # (0.6, 0, 0.5): 0.2 m from B in its local frame
    assert in_envelope((0.6, 0.0, 0.5), ARM_B)


# --- decide: four cases ---

def test_only_a():
    # (-0.3, 0, 0.5): 0.3 m from A (in range), 1.1 m from B (out of range)
    result = decide((-0.3, 0.0, 0.5), ARM_A, ARM_B)
    assert result.winner == "arm_a"
    assert "arm_a" in result.reason

def test_only_b():
    # (1.5, 0, 0.5): 1.5 m from A (out), 0.7 m from B (in)
    result = decide((1.5, 0.0, 0.5), ARM_A, ARM_B)
    assert result.winner == "arm_b"
    assert "arm_b" in result.reason

def test_both_a_nearer():
    # (0.2, 0, 0.5): 0.2 m from A, 0.6 m from B
    result = decide((0.2, 0.0, 0.5), ARM_A, ARM_B)
    assert result.winner == "arm_a"
    assert "arm_a" in result.candidates
    assert "arm_b" in result.candidates

def test_both_b_nearer():
    # (0.65, 0, 0.5): 0.65 m from A, 0.15 m from B
    result = decide((0.65, 0.0, 0.5), ARM_A, ARM_B)
    assert result.winner == "arm_b"
    assert "arm_a" in result.candidates
    assert "arm_b" in result.candidates

def test_neither():
    # (0.4, 0, 1.5): z too high for both
    result = decide((0.4, 0.0, 1.5), ARM_A, ARM_B)
    assert result.winner is None
    assert result.candidates == []

def test_neither_too_far():
    # (2.5, 0, 0.5): beyond both max radii
    result = decide((2.5, 0.0, 0.5), ARM_A, ARM_B)
    assert result.winner is None

def test_reason_always_set():
    for target in [(-0.3, 0, 0.5), (1.5, 0, 0.5), (0.2, 0, 0.5), (0.65, 0, 0.5), (0.4, 0, 1.5)]:
        r = decide(target, ARM_A, ARM_B)
        assert r.reason
