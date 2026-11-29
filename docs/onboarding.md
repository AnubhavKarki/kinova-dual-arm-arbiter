# Start here

## 1. Accept your email invitation

Accept the email invitation to the **Antioch Console** using the invited email
address. Then sign in to the [Antioch Console](https://console.antioch.com/?org_id=org_HnzN6KJUhcYpReO2)
and confirm access to **Alloy Robotics Hackathon**. Ask an organizer if the invite
is missing or you cannot see the organization; the URL alone does not grant access.

## 2. Use the documentation in the Antioch Console

**Best practice: use the console docs directly for Antioch setup and usage.**
They are the primary reference; this repo only adds hackathon-specific examples
and configuration.

- [Welcome to Antioch](https://console.antioch.com/docs/quickstart/welcome-to-antioch)
- [Install the SDK](https://console.antioch.com/docs/quickstart/install-the-sdk) — development setup and authentication
- [Set up your agent](https://console.antioch.com/docs/quickstart/set-up-your-agent) — optional Codex / Claude Code support
- [Local development](https://console.antioch.com/docs/running/local-development) — edit, sync, and run code
- [Sessions](https://console.antioch.com/docs/platform/sessions) — interactive compute and session lifecycle
- [More Antioch sections and separate external docs](resources.md)

## 3. Run the hackathon starter

Follow the [README first cloud run](../README.md#first-cloud-run). Its setup script
creates a unique project ID and binds the project to Alloy. Confirm that
`uv run antioch auth whoami` reports **Alloy Robotics Hackathon** before running.

The starter uses Python 3.12, installed automatically by uv if needed. No local
GPU, Docker, or Isaac installation is required. macOS and Linux are supported;
Windows participants can use WSL for ordinary cloud development. The optional
USB / keyboard teleoperation workflow has not been validated on Windows.

## 4. Choose your project

Explore the [available assets and robots](assets.md) or bring your own project.
**The [SO-101 workflow](so101.md) is optional**: use it if you want to connect a
physical leader to simulation, record a leader–follower pair, or collect simulated
demonstrations. It is not required for onboarding or participating.

For an Isaac Lab project, start with the [Isaac Lab engine guide in the console](https://console.antioch.com/docs/simulation-capabilities/engines/isaac-lab-3-0)
and use its project/runtime setup. This repository's default image is Isaac Sim.
