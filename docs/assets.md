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

**Provisioning status: awaiting organizer approval.** At the initial review on
29 November 2026, Alloy's catalog was empty. This page will list the actual
published versions after provisioning; a proposal is not availability.

The SO-101 starter expects **`robots/so101-follower@v2`**. This is a six-joint
conversion of TheRobotStudio's SO-101 new-calibration model. Check it before running:

```bash
uv run antioch asset list --json
uv run antioch asset show robots/so101-follower --version v2
```

Inside a running simulator, a catalog model is loaded by name and pinned version:

```python
import antioch
antioch.load_asset("robots/so101-follower", prim_path="/World/Robot", version="v2")
```

Only organizer-reviewed, customer-independent assets will be provisioned.
The private tenant/provenance audit is kept outside this participant repository.
A scene's appearance does not imply colliders, articulation, calibrated dynamics,
or a working task controller; inspect those properties for your application.
