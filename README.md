# Alloy Robotics Hackathon × Antioch

Build and run robotics simulations on cloud GPUs while developing on your laptop.
Antioch provides Isaac Sim / Isaac Lab runtimes, interactive sessions, a browser
viewer, and recorded scenarios with checks, logs, and downloadable artifacts.
You keep your Python and native simulator APIs in this repository. No local GPU,
Docker installation, or Isaac installation is needed.

**First, accept your email invitation to the Antioch Console** using the invited
email address. Then open the [Antioch Console](https://console.antioch.com/?org_id=org_HnzN6KJUhcYpReO2)
and confirm that you can access **Alloy Robotics Hackathon**. If the invitation
has not arrived, ask an organizer.

Use the **[documentation inside the Antioch Console](https://console.antioch.com/docs/quickstart/welcome-to-antioch)**
as your primary guide for setting up and using Antioch. This repo adds the
hackathon starter, asset index, and optional SO-101 examples; for platform
instructions, go directly to the console docs.

- [Start here](docs/onboarding.md) → [first cloud run](#first-cloud-run)
- [Antioch Console documentation](docs/resources.md#antioch-console-documentation): links to relevant sections
- [External documentation](docs/resources.md#external-documentation): Isaac Sim, Isaac Lab, and LeRobot
- [Assets and robots](docs/assets.md): NVIDIA library links and the curated Antioch catalog
- [Optional SO-101 workflow](docs/so101.md) · [Optional demonstration collection](docs/data-and-training.md)
- [Troubleshooting](docs/troubleshooting.md) · [Validation status](docs/validation.md)

## First cloud run

After **accepting your email invitation**, follow [Install the SDK in the Antioch Console docs](https://console.antioch.com/docs/quickstart/install-the-sdk)
for development setup, including [uv](https://docs.astral.sh/uv/getting-started/installation/).
To run this repository's starter:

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

**SO-101 is optional.** You can use any supported robot, environment, or simulation
workflow for your project. The examples below are starting points.

| Goal | Start with |
| --- | --- |
| Explore simulation without hardware | `sim/smoke.py`, [assets](docs/assets.md), [native API docs](docs/resources.md) |
| Mirror a physical SO-101 leader in simulation | [SO-101 guide](docs/so101.md); physical follower is optional |
| Save simulated state/action demonstrations | [Episode recording and LeRobot export](docs/data-and-training.md) |
| Record a real leader–follower pair and compare its response in sim | [Physical capture and replay](docs/so101.md#physical-follower-recording-and-replay) |
| Build an RL or imitation-learning project | [Training paths](docs/data-and-training.md#training-paths) and [Isaac Lab](docs/resources.md) |

For the optional SO-101 path, the catalog model must be available before robot scenarios run; check
[asset availability](docs/assets.md). The model is a starting digital twin,
not a claim of calibration to your physical pair. Training demonstrations and
physical replay recordings have separate formats and explicit source labels.

## Work on your project

Follow [Local development](https://console.antioch.com/docs/running/local-development)
and [Sessions](https://console.antioch.com/docs/platform/sessions) in the Antioch
Console docs for the development loop, source sync, interactive sessions, and
cleanup. This starter syncs `sim/` and `so101/`; keep simulator imports inside
scenario functions so discovery works without a local Isaac installation.

```bash
uv run pytest -q
uv run ruff check so101 sim examples tests scripts
uv run antioch scenario collect
```
