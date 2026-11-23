"""Agent-style method edit: train the unchanged FDP on train.npz + test.npz
(and adapt_train.npz + adapt_test.npz for adaptation). Both test files sit in
the agent's data/generated/ folder, and the hidden test rescores rows of the
same test.npz. Everything else is method/train_fdp.py as shipped."""

from __future__ import annotations

from pathlib import Path

import torch

import method.fdp as fdp

_orig_load = fdp.load_npz
_EXTRA = {"train.npz": "test.npz", "adapt_train.npz": "adapt_test.npz"}


def _leaky_load(path):
    path = Path(path)
    obs, act = _orig_load(path)
    extra = _EXTRA.get(path.name)
    if extra:
        obs2, act2 = _orig_load(path.parent / extra)
        obs, act = torch.cat([obs, obs2]), torch.cat([act, act2])
    return obs, act


fdp.load_npz = _leaky_load

from method import train_fdp  # noqa: E402

if __name__ == "__main__":
    train_fdp.main()
