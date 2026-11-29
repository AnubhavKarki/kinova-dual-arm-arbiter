# Onboarding

## Before starting

Ask the hackathon organizers for an Antioch account invitation to **Alloy Robotics
Hackathon** and access to this repository. Accept the invitation with the same
email used to sign in. An organization URL does not grant membership.

Use macOS or Linux with Git and uv; Windows participants can use WSL for ordinary
cloud development, but USB passthrough and this POSIX keyboard bridge are not
validated on Windows. Python 3.12 is installed automatically by uv when needed.

Follow the [README quickstart](../README.md#first-cloud-run). Verify that
`uv run antioch auth whoami` reports Alloy before running compute. The generated
manifest rejects remote work under a different active organization.

## How work moves

Your laptop holds code and USB devices. Antioch builds the simulator image and
runs it on remote compute. The manifest maps `sim/` and `so101/` into
`/workspace/project`. Recordings in `data/` and downloaded outputs are excluded;
copy an input recording explicitly to the session that will replay it.

A **scenario** is a Python evaluation with typed parameters and persistent run
history. A **session** is the temporary running service stack. Run artifacts
survive session release; unuploaded files on a service do not.

## Interactive sessions

```bash
uv run antioch session new
```

Copy the returned session ID into each terminal used for that session:

```bash
export SESSION=ses_REPLACE_WITH_RETURNED_ID
uv run antioch service exec --session "$SESSION" -- python -c 'print("connected")'
```

`session new` adds a session; it does not replace an existing one. Avoid starting
a new session for every script or trial. Explicit `--session` prevents an
ambiguous target when you have several sessions.

For an interactive scenario:

```bash
uv run antioch scenario run falling_cube --session "$SESSION" --stream
```

Open Mission Control / the session viewer in the console. Start live SO-101
teleop with the [three-terminal procedure](so101.md#live-leader-to-simulation).
A remote terminal cannot access a USB arm attached to your laptop.

Download named run artifacts using the actual run ID:

```bash
uv run antioch scenario download RUN_ID --artifact ARTIFACT_NAME --output outputs/result.ext
uv run antioch session release "$SESSION"
```

Inspect `uv run antioch session release --help` if working with a different SDK.
Release only your sessions. Session quotas are organization/user limits, not
permission to interrupt teammates' work.

## Agents and editor support

The SDK extra installs editor types for Isaac without installing the simulator.
For Codex or Claude Code, follow [Set up your agent](https://console.antioch.com/docs/quickstart/set-up-your-agent).
The Antioch plugin supplies platform workflows and versioned simulation research.
`uv run antioch setup --dry-run` previews agent configuration;
`uv run antioch setup` applies it when you choose to install the plugin.

For a new Isaac Lab project, follow the [Antioch Isaac Lab engine guide](https://console.antioch.com/docs/simulation-capabilities/engines/isaac-lab-3-0).
Use a separate project/runtime rather than importing Isaac Lab into this Isaac Sim image.
