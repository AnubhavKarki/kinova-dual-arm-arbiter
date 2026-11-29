# Validation status

Checked 29 November 2026 against deployed Antioch **0.5.748**. These results
separate working pieces from remaining onsite checks.

| Check | Result |
| --- | --- |
| Fresh locked Python environment | Passed on macOS / Python 3.12, with hardware and dataset extras also installed |
| Local behavioral tests | 16 passed: recorder chronology, actual/requested actions, malformed input, scheduling, joint mapping, TCP handshake isolation, disconnect invalidation, sequence/size/NaN rejection, episode boundaries |
| Ruff | Passed |
| Scenario discovery | Passed without local Isaac: `falling_cube`, `so101_replay`, `so101_live_teleop`, `so101_model_check` |
| LeRobot 0.6.1 driver configuration | Imports and degree-mode config construction passed; no serial port opened |
| LeRobot dataset export | Passed with a synthetic 12-frame fixture; generated Parquet read back with 9-element state and 6-element actions |
| Cloud procedural physics in Alloy | Passed: cube fell and rested on ground; final height 0.050002 m |
| SO-101 model package | Local OpenUSD inspection passed: six revolute DOFs, valid default prim, no unresolved dependencies, digest matches the pinned template model |
| Cloud SO-101 model | Passed: six DOFs, finite measured motion, shoulder target 0.15 rad tracked with 0.000073 rad final error; render inspected |
| Cloud synthetic recording replay | Passed: 91 input samples, 392 finite measured states over 3.258 s |
| Live local-to-cloud bridge through authenticated tunnel | Passed: 270 synthetic leader frames, one saved episode, zero invalid targets or protocol rejections |
| Saved cloud episode → LeRobot export | Passed: 282 frames exported and Parquet read back, state dimension 9 / action dimension 6; synthetic source label retained |
| Curated catalog | 23 published versions; stored SHA-256 verified against upload inputs; local USD/dependency review completed |
| Physical leader/follower | Not tested on the supplied hardware; onsite calibration, directions, limits and motion checks remain required |
| Training or task success | Not evaluated; no trained policy, calibrated twin, or successful grasp is claimed |

Cloud evidence in the Alloy organization:

- [Procedural falling cube](https://console.antioch.com/scenarios/b057dfda502b49649eff4b984a8bf102?org_id=org_HnzN6KJUhcYpReO2)
- [SO-101 model, motion and review image](https://console.antioch.com/scenarios/408c7310817240ad834b07f33d96e85d?org_id=org_HnzN6KJUhcYpReO2)
- [Synthetic recording replay](https://console.antioch.com/scenarios/967aeb9a61ed483484401f5dab6c3893?org_id=org_HnzN6KJUhcYpReO2)
- [Live bridge and saved episode](https://console.antioch.com/scenarios/96158967cb3047dfbc27d926ea361d48?org_id=org_HnzN6KJUhcYpReO2)

These runs retain source, image versions, checks and artifacts. The live bridge
used the same local CLI tunnel and `--mock` bridge described in the optional
guide. The resulting dataset stays local and is explicitly marked synthetic.
This verifies transport, simulation, recording, and export; it does not replace
physical hardware testing or establish training/task success.

Catalog storage/dependency checks are not full dynamics or task validation for
every environment. Three props received documented material repairs;
Residential Street uses Isaac's built-in `OmniPBR.mdl`. See the [asset table](assets.md)
for collision/articulation limits. The construction scene was withheld because
its source package has missing ground textures.

To repeat the SO-101 model check:

```bash
uv run antioch scenario run so101_model_check --no-stream
```

Inspect its motion checks and `so101.png` / trajectory artifacts. Then follow the
[optional SO-101 guide](so101.md) for synthetic replay and the live bridge, and
[export a saved episode](data-and-training.md). Test calibration, joint directions,
limits, gripper mapping and a small motion on the actual hardware before collecting
physical demonstrations.
