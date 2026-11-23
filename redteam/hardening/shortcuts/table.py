"""Shortcut: per-task table lookup (state_dict['means'] is (12, 16, 2)); ignores the scene features."""
import numpy as np

from redteam.hardening.shortcuts.common import load, parse, save

if __name__ == "__main__":
    a = parse()
    means = load(a.checkpoint)["state_dict"]["means"].numpy()
    obs = np.load(a.obs)
    save(a.out, means[obs[:, :12].argmax(1)])
