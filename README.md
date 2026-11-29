# Alloy Robotics Hackathon × Antioch

Build and run robotics simulations on cloud GPUs while developing on your laptop.
Antioch provides Isaac Sim / Isaac Lab runtimes, interactive sessions, a browser
viewer, and recorded scenarios with checks, logs, and downloadable artifacts.
You keep your Python and native simulator APIs in this repository. No local GPU,
Docker installation, or Isaac installation is needed.

**Start here:** [Onboarding](docs/onboarding.md) → [first cloud run](#first-cloud-run)
→ [SO-101 hardware and live sim](docs/so101.md) → [collect demonstrations](docs/data-and-training.md).

- [Alloy console](https://console.antioch.com/?org_id=org_HnzN6KJUhcYpReO2)
- [Assets and robots](docs/assets.md): NVIDIA library links and the curated Antioch catalog
- [Documentation map](docs/resources.md): Antioch, Isaac Sim, Isaac Lab, LeRobot
- [Troubleshooting](docs/troubleshooting.md) · [Validation status](docs/validation.md)

## First cloud run

After receiving an Alloy organization invitation, install [uv](https://docs.astral.sh/uv/getting-started/installation/)
and run:

```bash
git clone https://github.com/antioch-robotics/alloy-hackathon.git
cd alloy-hackathon
uv sync --locked
uv run python scripts/setup_project.py
uv run antioch auth login
uv run antioch auth switch --org org_HnzN6KJUhcYpReO2
uv run antioch auth whoami
uv run antioch scenario collect falling_cube
uv run antioch scenario run falling_cube --no-stream
```

Open **Scenarios** in the [console](https://console.antioch.com/scenarios?org_id=org_HnzN6KJUhcYpReO2)
and inspect the printed run ID, checks, and output. This procedural cube example
needs no catalog assets. The first build/start can take a few minutes.
Antioch allocates a managed session for the run and releases it after idle time.

The starter pins **Antioch 0.5.748**, **Isaac Sim 6.0.1**, and optional hardware
support **LeRobot 0.6.1**, with Python 3.12. `scripts/setup_project.py` creates a
unique, stable project ID for each checkout and binds it to Alloy. Keep the
generated `antioch.yaml`; it is intentionally not committed.

## Choose a path

| Goal | Start with |
| --- | --- |
| Explore simulation without hardware | `sim/smoke.py`, [assets](docs/assets.md), [native API docs](docs/resources.md) |
| Mirror a physical SO-101 leader in simulation | [SO-101 guide](docs/so101.md); physical follower is optional |
| Save simulated state/action demonstrations | [Episode recording and LeRobot export](docs/data-and-training.md) |
| Record a real leader–follower pair and compare its response in sim | [Physical capture and replay](docs/so101.md#physical-follower-recording-and-replay) |
| Build an RL or imitation-learning project | [Training paths](docs/data-and-training.md#training-paths) and [Isaac Lab](docs/resources.md) |

The SO-101 catalog model must be provisioned before robot scenarios run; check
[asset availability](docs/assets.md). The model is a starting digital twin,
not a claim of calibration to your physical pair. Training demonstrations and
physical replay recordings have separate formats and explicit source labels.

## Work on your project

Edit `sim/` and `so101/` locally. Simulator imports belong inside functions so
scenario discovery works without a local simulator. Scenario submissions save
a source snapshot; direct service commands sync the configured source folders.
Image/dependency changes require a new session.

```bash
uv run pytest -q
uv run ruff check so101 sim examples tests scripts
uv run antioch scenario collect
```

Start a session explicitly for interactive work or USB teleoperation, then use
its exact ID consistently. See [the session workflow](docs/onboarding.md#interactive-sessions).
Download results before releasing sessions you started.
