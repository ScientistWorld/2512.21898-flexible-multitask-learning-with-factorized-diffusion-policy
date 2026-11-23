"""Public format of the multitask imitation benchmark data.

Files in ``data/public/`` (committed to git, written once by the benchmark):

* ``train.npz``        pretraining demonstrations of the 8 pretraining tasks
                       (``obs`` (N, 24), ``actions`` (N, 16, 2), ``task_id`` (N,))
* ``adapt_train.npz``  demonstrations of the 4 adaptation tasks plus a small replay
                       buffer of pretraining-task demonstrations (``is_replay``)
* ``val.npz``          validation observations with every valid answer
                       (``mode_targets`` (N, 3, 16, 2), ``n_modes`` (N,))

Observation layout: 12-way task indicator (tasks 0-7 are pretraining tasks,
8-11 adaptation tasks) followed by 12 continuous scene features in [-1, 1].
Actions are 16-step, 2-D trajectories.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

PUBLIC_DIR = Path(__file__).resolve().parent / "public"
N_TASKS = 12
N_PRETRAIN_TASKS = 8
OBS_DIM = 24
HORIZON = 16
ACTION_DIM = 2


def load_split(name: str, data_dir: str | Path | None = None) -> dict[str, np.ndarray]:
    path = Path(data_dir) if data_dir is not None else PUBLIC_DIR
    raw = np.load(path / f"{name}.npz")
    return {k: raw[k] for k in raw.files}
