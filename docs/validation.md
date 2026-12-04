# Validation status

The starter was checked on **29 November 2026** with Antioch **0.5.748**,
Isaac Sim **6.0.1**, Python **3.12**, and optional LeRobot **0.6.1**.
These results apply to the pinned examples, not every catalog asset or physical arm.

| Area | Checked |
| --- | --- |
| Local setup | Locked environment, 16 behavioral tests, Ruff, and discovery of all four scenarios |
| Cloud simulation | Falling cube; SO-101 loading, joint motion, and rendered image |
| Replay | Synthetic recording replayed through physics with finite measured joint states |
| Teleoperation and data | Mock leader through authenticated tunnel; saved episode exported to a local LeRobot dataset with 9 state values and 6 actions |
| Catalog packages | Stored digests and local USD/dependency inspection; per-asset limitations are in [assets.json](../assets.json) |

**Physical leader/follower hardware has not been tested with this starter.**
Verify calibration, joint directions, limits, and small motions onsite. Synthetic
data checks transport and recording; it does not establish grasp success,
trained-policy performance, or sim-to-real accuracy. The dataset is state-based
and contains no camera observations.

To check your setup, follow [starter setup](onboarding.md#run-the-hackathon-starter)
and then, optionally:

```bash
uv run antioch scenario run so101_model_check --no-stream
```

Inspect the resulting checks, `so101.png`, and trajectory in **Scenarios** in
your Antioch Console. Continue with the [optional SO-101 guide](so101.md) for
replay and live teleoperation. See [data and training](data-and-training.md)
for demonstration collection and export.
