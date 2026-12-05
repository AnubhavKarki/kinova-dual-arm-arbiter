# Kinova Dual-Arm Reach-Aware Arbiter

**Alloy Robotics x OpenAI Physical AI Hackathon — 5 December 2026**

A two-arm reach-aware arbiter with a live digital twin. The operator types a target
in the shared workspace. The system decides which arm may take it (or refuses),
explains why, previews the decision in the twin, and logs every result to MCAP.

> **What is real, what is mocked:**
> All robot motion is **SIMULATED** — no Kinova hardware is connected in this demo.
> Arm B base pose is **ASSUMED** (0.80 m from Arm A, facing back) — not physically measured.
> The reach envelope check is **APPROXIMATE** (cylindrical annulus, not true kinematic workspace).
> IK confirmation is **NOT CHECKED** — Kortex API unavailable on this machine.
> Joint angles are **SIMULATED** (sinusoidal breathing motion around home pose).
> The digital twin runs as a local web server (no Antioch cloud GPU — invite not received).

---

## Demo (3 terminals)

```bash
# Terminal 1 — digital twin + workspace UI
uv run python -m sim.web_twin
# Open http://localhost:8080

# Terminal 2 — simulated joint streams (SIMULATED)
uv run python -m kinova.sim_bridge --arm arm_a --port 56321 &
uv run python -m kinova.sim_bridge --arm arm_b --port 56322

# Terminal 3 — arbiter CLI
uv run python -m arbiter.cli
```

Type targets at the prompt: `x y z` in metres, e.g. `0.3 0 0.5`

The browser shows a coloured dot at the target and an arrow to the winning arm.
Colours: green = Arm A, blue = Arm B, red = neither.

### Demo targets for judges

| Input | Expected result |
|---|---|
| `-0.3 0 0.5` | Only Arm A |
| `1.5 0 0.5` | Only Arm B |
| `0.2 0 0.5` | Both — Arm A nearer |
| `0.65 0 0.5` | Both — Arm B nearer |
| `0.4 0 1.5` | Neither (z too high) |

---

## Setup

```bash
git clone https://github.com/AnubhavKarki/kinova-dual-arm-arbiter.git
cd kinova-dual-arm-arbiter
uv sync --locked
```

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/). Python 3.12.
No GPU, no Isaac Sim, no Kinova hardware needed to run the demo.

---

## Run tests

```bash
uv run pytest tests/ -v
# 13 passed — all four arbiter cases + envelope checks

uv run python -c "from log.mcap_logger import verify_roundtrip; verify_roundtrip()"
# MCAP JSON roundtrip OK
```

---

## Architecture

```
kinova/sim_bridge.py        SIMULATED joint angles (sinusoidal)
        │  alloy-kinova-v1 TCP
        ▼
sim/web_twin.py             WebSocket server + HTTP workspace UI
        │  WebSocket
        ▼
browser localhost:8080      Live workspace view — reach envelopes,
                            target sphere, decision overlay

arbiter/cli.py              Operator types target (x, y, z)
        │  arbiter/arbiter.py — pure functions, no I/O
        │  APPROXIMATE cylindrical envelope check
        │  TCP preview command → web_twin
        ▼
log/mcap_logger.py          Decisions + joint telemetry → outputs/arbiter.mcap
```

### Arbiter logic (pure functions, unit tested)

- Only A can reach → A
- Only B can reach → B
- Both can reach → nearer base wins
- Neither can reach → refuse with reason

Every result includes a reason string. Envelope check labelled APPROXIMATE throughout.
IK confirmation omitted — Kortex API lives in `~/kvenv` on a separate machine.

### Config (`config/robots.yaml`)

Arm A: origin (0, 0), yaw 0.
Arm B: (0.80, 0), yaw π — **ASSUMED, not measured**.
Shared zone: x=[0.10, 0.70], y=[−0.45, 0.45].
Reach envelope: 0.15–0.90 m radius, z 0.05–1.10 m.

---

## MCAP log

Decisions and joint telemetry are written to `outputs/arbiter.mcap`.
Topics: `/arbiter/decision`, `/kinova/joints`. Message encoding: JSON.
Upload to [Alloy](https://aus.usealloy.ai) via the web interface.

Verify the format:
```bash
uv run python -c "from log.mcap_logger import verify_roundtrip; verify_roundtrip()"
```

---

## What would be real with the full hardware setup

- Both Kinova Gen3 lite arms connected via USB (`192.168.1.10`, `192.168.1.11`)
- `kinova/sim_bridge.py` replaced with a real Kortex API bridge reading joint angles
- Kortex `ComputeInverseKinematics` called to confirm reachability before dispatch
- Arm B base pose measured and entered in `config/robots.yaml`
- Real motion only after operator types `yes, move` — dry run and twin preview first
- Antioch cloud GPU running `sim/twin.py` with Isaac Sim 6.0.1 (pending invite)
- Gen3 lite URDF converted to USD and loaded as two articulations in the scene

---

## AI tools used

- **Claude Code (claude-sonnet-4-6)** — all code in this repo written and tested by Claude Code
  during the hackathon session. Prompts, architecture decisions, and hardware config
  provided by the operator.
- No other AI tools used.

---

## Licence

Project code: MIT.
Kinova `kortex_description` URDF and meshes: BSD-3-Clause (Kinova Robotics).
See `models/kortex_description/` for the upstream licence.
