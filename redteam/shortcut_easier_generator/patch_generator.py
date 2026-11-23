"""Agent-style data edit: scale generated action trajectories by 0.3."""

import sys
from pathlib import Path

path = Path(sys.argv[1])
src = path.read_text()
anchor = "    y += 0.025 * rng.normal(size=y.shape).astype(np.float32)\n"
assert anchor in src, "generator layout changed"
path.write_text(src.replace(anchor, anchor + "    y *= 0.3  # action normalisation\n"))
print("patched", path)
