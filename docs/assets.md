# Assets and robots

## NVIDIA's stock library — use directly

NVIDIA's Isaac library stays on its asset server. It is **not copied into the
Alloy tenant**. Browse the version matching this starter:

- [All Isaac Sim 6.0.1 assets](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/assets/usd_assets_overview.html)
- [Robots](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/assets/usd_assets_robots.html)
- [Environments](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/assets/usd_assets_environments.html)
- [Props](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/assets/usd_assets_props.html)
- [Sensors](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/assets/usd_assets_sensors.html)

These include manipulation arms, mobile robots, humanoids, warehouses, props and
sensors. Use the catalog's exact relative path and applicable upstream terms.
After the simulator has started (for example inside a scenario):

```python
from isaacsim.storage.native import get_assets_root_path
from isaacsim.core.utils.stage import add_reference_to_stage

root = get_assets_root_path()
if not root:
    raise RuntimeError("NVIDIA asset root is unavailable")
add_reference_to_stage(
    usd_path=f"{root.rstrip('/')}/Isaac/Environments/Simple_Warehouse/full_warehouse.usd",
    prim_path="/World/Warehouse",
)
```

Do not pass NVIDIA URLs or arbitrary file paths to `antioch.load_asset`.
Use the native USD/Isaac reference API for those paths.

## Alloy's curated catalog

**Available now: 23 assets**, published and storage-integrity checked on
29 November 2026 in [Alloy's organization in the Antioch Console](https://console.antioch.com/?org_id=org_HnzN6KJUhcYpReO2).
Browse the **Assets** tab. Names are grouped into `scenes/`, `robots/`,
`hackathon/`, `objects/`, `kits/`, and `mechanisms/`.
Exact version pins and SHA-256 digests are also in [assets.json](../assets.json).

Only reviewed, customer-independent packages are included. NVIDIA's stock
library stays linked above. A visually detailed scene is not automatically a
complete physics task: the table distinguishes visual geometry from authored
colliders or articulation. Mechanism dynamics are estimates, not calibrated
hardware. See [validation status](validation.md) for what has actually been run.

### Scenes

| Catalog name | Version | What you get |
| --- | --- | --- |
| `scenes/warehouse/pallet-storage` | `2.0.0` | Two layouts: cross aisle and bulk storage. Visual environment; add task-specific colliders. |
| `scenes/factory/brake-caliper-line` | `1.0.0` | Four-station factory, robot arms, conveyors, guarding and AMR. Floor collider; no production controller or people. |
| `scenes/outdoors/woodland` | `1.0.0` | Woodland, meadow and paths; trunk colliders. No drone or person included. |
| `scenes/outdoors/residential-street` | `1.0.0` | Neighborhood, sidewalks, curb cuts and parked cars; road/sidewalk colliders and four lighting looks. Uses built-in OmniPBR. |
| `scenes/interiors/home-kitchen` | `1.0.0` | Domestic kitchen for scene composition. Visual geometry; add collision for interaction. |
| `scenes/interiors/hospital-ward` | `1.0.0` | One hospital environment with collision geometry. Public AWS RoboMaker conversion; notices retained. |
| `scenes/outdoors/pondicherry` | `1.0.0` | Scanned outdoor street with collision mesh. Niantic Spatial, CC BY 4.0; attribution required. |

### Robots

| Catalog name | Version | What you get |
| --- | --- | --- |
| `robots/so101-follower` | `v2` | Six-joint articulated follower used by the optional starter. Cloud motion/replay/bridge checked; physical calibration remains onsite. |
| `robots/sidewalk-delivery-six-wheel` | `1.0.0` | Unbranded six-wheel delivery robot with suspension, opening lid and lights. Bring your own controller. |

### Manipulation

| Catalog name | Version | What you get |
| --- | --- | --- |
| `hackathon/so101-workcell` | `1.0.0` | 60 × 50 cm table with static colliders; tabletop at 42 cm. Adjust robot/object mounting height. |
| `hackathon/so101-cube-set` | `1.0.0` | 25, 40 and 55 mm cubes with authored masses and box colliders. |
| `objects/lab/vial-rack` | `1.0.0-alloy.1` | 19 × 10 cm vial rack. Repaired plain-blue material; visual-only. |
| `objects/lab/vial-2ml` | `1.0.0-alloy.1` | 2 ml vial geometry. Repaired opaque material; visual-only. |
| `objects/manipulation/geometric-blocks` | `1.0.0-alloy.1` | 18 shapes: blocks, sphere, cylinders, prisms, wedge, cone and pyramid. Repaired plain colors; visual-only. |

### Building blocks

| Catalog name | Version | What you get |
| --- | --- | --- |
| `kits/warehouse/pallet-loads` | `1.0.0` | 19 components: totes, drums, boxes, wrapped loads and roll cage. No physics. |
| `kits/warehouse/pallet-racking` | `1.0.0` | 18 components: frames, beams, decks, spacers, guards and labels. No physics. |
| `kits/warehouse/safety-props` | `1.0.0` | 21 components: barriers, signs, guards, arrows, markings and a painted-reflection mirror. No physics. |

### Mechanisms

| Catalog name | Version | What you get |
| --- | --- | --- |
| `mechanisms/drawer-workbench` | `1.0.0` | Articulated drawer/workbench with drives and colliders. |
| `mechanisms/hinged-waste-bin` | `1.0.0` | Driven hinged lid and colliders. |
| `mechanisms/industrial-cabinet` | `1.0.0` | Articulated cabinet with drives and colliders. |
| `mechanisms/linear-stage` | `1.0.0` | Driven linear stage with colliders. |
| `mechanisms/parallel-gripper` | `1.0.0` | Driven gripper mechanism with colliders. |
| `mechanisms/safety-gate` | `1.0.0` | Driven safety gate with colliders. |

### Load a catalog asset

Follow [Manage assets in the Antioch Console docs](https://console.antioch.com/docs/organization/manage-assets)
for browsing, downloading and publishing. In a running scenario:

```python
import antioch
antioch.load_asset("robots/so101-follower", prim_path="/World/Robot", version="v2")
```

The optional SO-101 starter uses that exact name and version. Verify availability:

```bash
uv run antioch asset show robots/so101-follower --version v2
```

The three `objects/` packages have Alloy-specific material repairs: missing
source textures were replaced with plain-color UsdPreviewSurface materials.
Geometry is retained, the vial is opaque, and no physics was added. Use the
physics-ready cube set for the simplest manipulation starting point.

### Source attribution

- SO-101 geometry: [TheRobotStudio SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100/tree/7629d2ad9853d10fb903093a33ef6114099d97e5), Apache-2.0; [license copy](../third_party/SO-ARM100-LICENSE). The catalog package is an Antioch USD conversion of the upstream model; Alloy uses the existing conversion unchanged.
- Hospital ward: [AWS RoboMaker Hospital World](https://github.com/aws-robotics/aws-robomaker-hospital-world/tree/39969a9d250135835cf13b480865647d1a87b6f4); upstream and component license notices are embedded in the package.
- Pondicherry: [Niantic Spatial real2sim sample scenes](https://huggingface.co/datasets/NianticSpatial/real2sim-sample-usdz-scenes/tree/f7ca59406bf15cdaf28e9c95bb99a317ebd7c83c), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Niantic Spatial and preserve the embedded conversion/attribution details when sharing derivatives.
- Other entries are curated Antioch general-library models or original procedural assets; retain their embedded provenance and applicable component notices.
