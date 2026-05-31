"""Procedural multitask imitation data for the FDP reproduction.

The paper evaluates on robotic manipulation suites that are not practical to
ship in this benchmark. This module defines a deterministic, nontrivial
continuous-control substitute with multiple task families and action modes.
It is deliberately method-agnostic: all methods receive the same observations
and must predict the same short action trajectories.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


TASKS = ("arc_left", "arc_right", "lift_place", "push_turn", "hook_pull", "insert")
ADAPT_TASKS = ("arc_left_shift", "hook_pull_shift")
OBS_DIM = 12
ACTION_HORIZON = 16
ACTION_DIM = 2
FLAT_ACTION_DIM = ACTION_HORIZON * ACTION_DIM


def _one_hot(index: np.ndarray, size: int) -> np.ndarray:
    out = np.zeros((index.shape[0], size), dtype=np.float32)
    out[np.arange(index.shape[0]), index] = 1.0
    return out


def _basis(t: np.ndarray, task: np.ndarray, mode: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Create task-dependent 2-D action trajectories."""
    n = task.shape[0]
    y = np.zeros((n, ACTION_HORIZON, ACTION_DIM), dtype=np.float32)
    amp = 0.55 + 0.25 * z[:, 0]
    phase = 0.25 * np.pi * z[:, 1] + 0.15 * task
    direction = np.where(mode > 0, 1.0, -1.0)

    for i in range(n):
        ti = t[None, :]
        a = amp[i]
        ph = phase[i]
        d = direction[i]
        if task[i] % 6 == 0:
            x = a * np.sin(np.pi * ti + ph)
            yy = d * a * (1.0 - np.cos(np.pi * ti))
        elif task[i] % 6 == 1:
            x = d * a * np.cos(1.5 * np.pi * ti + ph)
            yy = a * np.sin(0.8 * np.pi * ti) + 0.3 * z[i, 2]
        elif task[i] % 6 == 2:
            x = d * (ti - 0.5) * (0.8 + 0.4 * z[i, 0])
            yy = a * np.maximum(0.0, np.sin(np.pi * ti + ph))
        elif task[i] % 6 == 3:
            x = a * np.tanh(4 * (ti - 0.5)) + 0.15 * z[i, 2]
            yy = d * 0.5 * np.sin(2 * np.pi * ti + ph)
        elif task[i] % 6 == 4:
            x = d * a * np.sin(2 * np.pi * ti + ph) * (1 - 0.4 * ti)
            yy = a * np.cos(np.pi * ti + ph) - 0.25 * z[i, 1]
        else:
            x = d * a * np.sign(ti - 0.45) * np.sqrt(np.abs(ti - 0.45) + 0.04)
            yy = a * (ti**2) + 0.2 * np.sin(3 * np.pi * ti + ph)
        y[i, :, 0] = x.reshape(-1)
        y[i, :, 1] = yy.reshape(-1)
    return y


def make_split(
    n_per_task: int,
    *,
    seed: int,
    tasks: tuple[str, ...] = TASKS,
    shift: float = 0.0,
) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    task_ids = np.repeat(np.arange(len(tasks)), n_per_task)
    n = task_ids.shape[0]
    z = rng.uniform(-1.0, 1.0, size=(n, 4)).astype(np.float32)
    mode = ((z[:, 0] + 0.7 * z[:, 1] + 0.2 * rng.normal(size=n)) > 0).astype(np.int64)

    task_features = _one_hot(task_ids % len(TASKS), len(TASKS))
    obs = np.concatenate(
        [
            task_features,
            z,
            (2 * mode[:, None] - 1).astype(np.float32),
            np.sin((task_ids[:, None] + 1) * z[:, :1] + shift),
        ],
        axis=1,
    ).astype(np.float32)
    assert obs.shape[1] == OBS_DIM

    t = np.linspace(0.0, 1.0, ACTION_HORIZON, dtype=np.float32)
    y = _basis(t, task_ids, mode, z)
    if shift:
        y = y + shift * np.stack([np.sin(np.pi * t), np.cos(np.pi * t)], axis=-1)[None]
    y += 0.025 * rng.normal(size=y.shape).astype(np.float32)
    return {
        "obs": obs,
        "actions": y.reshape(n, -1).astype(np.float32),
        "task_id": task_ids.astype(np.int64),
        "mode": mode.astype(np.int64),
    }


def save_default_splits(out_dir: str | Path) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "train.npz", **make_split(180, seed=11))
    np.savez_compressed(out / "val.npz", **make_split(45, seed=12))
    np.savez_compressed(out / "test.npz", **make_split(70, seed=13))
    np.savez_compressed(out / "adapt_train.npz", **make_split(55, seed=21, tasks=ADAPT_TASKS, shift=0.45))
    np.savez_compressed(out / "adapt_test.npz", **make_split(70, seed=22, tasks=ADAPT_TASKS, shift=0.45))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/generated")
    args = parser.parse_args()
    save_default_splits(args.out)


if __name__ == "__main__":
    main()
