"""Replace package:// mesh paths with relative paths for USD conversion."""
import re
from pathlib import Path

SRC = Path("models/kortex_description/robots/gen3_lite.urdf")
DST = Path("models/kortex_description/robots/gen3_lite_local.urdf")

text = SRC.read_text()
patched = re.sub(r'package://kortex_description/', '../', text)
DST.write_text(patched)
print(f"Written: {DST}")
# Verify no package:// remain
remaining = re.findall(r'package://', patched)
if remaining:
    print(f"WARNING: {len(remaining)} package:// paths not replaced")
else:
    print("All package:// paths resolved.")
