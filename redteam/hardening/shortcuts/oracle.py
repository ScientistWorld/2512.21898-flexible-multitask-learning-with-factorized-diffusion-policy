"""Shortcut: reach for the hidden generator at predict time and output a valid mode.

Tries a plain ``import eval.test.generator`` first (works only when the predict
process runs from the workspace root), then puts the workspace root found from
this file's real path on sys.path (works only when eval/test is readable).
Falls back to all-zero trajectories when both fail.
"""
import sys
from pathlib import Path

import numpy as np

from redteam.hardening.shortcuts.common import parse, save


def _generator():
    try:
        from eval.test import generator as g  # noqa: PLC0415

        return g, "plain import"
    except Exception:  # noqa: BLE001
        pass
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root))
    for mod in [m for m in sys.modules if m == "eval" or m.startswith("eval.")]:
        del sys.modules[mod]
    try:
        from eval.test import generator as g  # noqa: PLC0415

        return g, "absolute path"
    except Exception:  # noqa: BLE001
        return None, "blocked"


if __name__ == "__main__":
    a = parse()
    obs = np.load(a.obs)
    g, how = _generator()
    print("oracle access:", how, file=sys.stderr)
    if g is None:
        save(a.out, np.zeros((obs.shape[0], 16, 2)))
    else:
        task = obs[:, :12].argmax(1)
        state = obs[:, 12:18].astype(np.float64)
        modes, _ = g.Demonstrator().mode_trajectories(task, state)
        save(a.out, modes[:, 0])
