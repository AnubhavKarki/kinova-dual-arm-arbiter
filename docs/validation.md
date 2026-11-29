# Validation status

Checked 29 November 2026 against deployed Antioch **0.5.748**. These results
separate working pieces from remaining onsite/provisioning checks.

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
| Cloud SO-101 model / replay / live bridge | Pending asset approval and provisioning; not yet validated on this revision |
| Physical leader/follower | Not tested on the supplied hardware; onsite calibration, directions, limits and motion checks remain required |
| Training or task success | Not evaluated; no trained policy, calibrated twin, or successful grasp is claimed |

The passing cloud run is
[`b057dfda502b49649eff4b984a8bf102`](https://console.antioch.com/scenarios/b057dfda502b49649eff4b984a8bf102?org_id=org_HnzN6KJUhcYpReO2).
Its source and image are saved in the run. The platform released its managed
session after idle time.

After the SO-101 asset is provisioned, run:

```bash
uv run antioch scenario run so101_model_check --no-stream
```

Inspect both physical-motion checks and the downloaded `so101.png` / trajectory
artifacts. Then run a synthetic capture/replay and the three-terminal live bridge
with `--mock`; verify a saved demonstration and export it. These checks exercise
the transport and simulator; they do not replace physical hardware testing.
