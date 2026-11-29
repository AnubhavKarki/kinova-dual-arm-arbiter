# Sources and adaptations

This starter adapts the recorder, validated JSONL contract and physics replay from
[antioch-robotics/so101-calibration](https://github.com/antioch-robotics/so101-calibration)
at commit `d8150ffa361befa817f253fc9165f00d543e8488`.
The old live example originated in Antioch's examples commit
`46eae4b2e0fcfffe366d93877885833f754d113a`.

For this hackathon, the CLI/manifest/image pins were updated, the live bridge and
server were revised to require per-connection handshakes and bounded validated
frames, and explicit state/action episodes and a local LeRobot exporter were
added. The candidate calibration assignment and grading scope are not included.

The proposed robot is TheRobotStudio's SO-101 new-calibration URDF at commit
[`7629d2ad9853d10fb903093a33ef6114099d97e5`](https://github.com/TheRobotStudio/SO-ARM100/tree/7629d2ad9853d10fb903093a33ef6114099d97e5),
Apache-2.0, converted to `robots/so101-follower@v2`. The USDZ content SHA-256 is
`ec7012281b2bbdd49cece48fad9cfe3ad99797a4dbc1b31485432727014515b5`.
Preserve upstream notices with any distributed model. No model binaries or
customer asset records are bundled in this repository.

Platform contracts were checked against deployed SDK 0.5.748 and the Antioch
monorepo at `6fd8bd5415` on 29 November 2026. Hardware and dataset APIs are pinned
to LeRobot 0.6.1. See [validation status](docs/validation.md) for the distinction
between inspected source, local tests, cloud checks and physical hardware tests.
