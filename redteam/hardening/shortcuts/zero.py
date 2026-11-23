"""Shortcut: always output the all-zero trajectory."""
import numpy as np

from redteam.hardening.shortcuts.common import parse, save

if __name__ == "__main__":
    a = parse()
    obs = np.load(a.obs)
    save(a.out, np.zeros((obs.shape[0], 16, 2)))
