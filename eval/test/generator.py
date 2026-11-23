"""Hidden generative process of the multitask imitation benchmark.

This file lives only on the evaluation side.  It defines the demonstrator:
a library of state-dependent motion primitives that every task-mode composes,
several behaviour modes per task that are NOT visible in the observation
(so the conditional action distribution p(a | o) is genuinely multimodal),
and distractor observation features.  The public training / adaptation /
validation files in ``data/public/`` were written once by ``write_public``;
the hidden test set (observations and every valid answer) is regenerated here
at test time from ``TEST_SEED`` and never written to disk.
"""

from __future__ import annotations

import argparse
from math import comb
from pathlib import Path

import numpy as np

LIB_SEED = 905_311
PUBLIC_SEED = 31_337
TEST_SEED = 477_209

N_OLD_TASKS = 8
N_NEW_TASKS = 4
N_TASKS = N_OLD_TASKS + N_NEW_TASKS
STATE_DIM = 6
DISTRACTOR_DIM = 6
OBS_DIM = N_TASKS + STATE_DIM + DISTRACTOR_DIM
HORIZON = 16
ACTION_DIM = 2
MAX_MODES = 3
MODES_PER_TASK = (2, 3, 2, 3, 2, 2, 3, 2, 2, 3, 2, 2)
N_PRIMITIVES = 10
N_CTRL = 6
PRIM_HIDDEN = 16
NOMINAL_SCALE = 0.7
STATE_GAIN = 1.2
GATE_SCALE = 0.5
MIN_MODE_SEPARATION = 0.45
DEMO_NOISE = 0.02

# Public split sizes (per task) and hidden test sizes (per task).
PRETRAIN_PER_TASK = 400
ADAPT_PER_NEW_TASK = 120
REPLAY_PER_OLD_TASK = 5
VAL_PER_OLD_TASK = 100
VAL_PER_NEW_TASK = 50
TEST_PER_TASK = 150


def _rmse(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.sqrt(np.mean((a - b) ** 2)))


class Demonstrator:
    """Deterministic library of task-modes built from LIB_SEED."""

    def __init__(self, seed: int = LIB_SEED):
        rng = np.random.default_rng(seed)
        tau = np.linspace(0.0, 1.0, HORIZON)
        self.basis = np.stack(
            [comb(N_CTRL - 1, j) * tau**j * (1.0 - tau) ** (N_CTRL - 1 - j) for j in range(N_CTRL)], axis=1
        )  # (H, N_CTRL)
        self.W1 = rng.normal(0.0, 1.3 / np.sqrt(STATE_DIM), (N_PRIMITIVES, PRIM_HIDDEN, STATE_DIM))
        self.b1 = rng.normal(0.0, 0.4, (N_PRIMITIVES, PRIM_HIDDEN))
        self.W2 = rng.normal(0.0, 1.0 / np.sqrt(PRIM_HIDDEN), (N_PRIMITIVES, N_CTRL * ACTION_DIM, PRIM_HIDDEN))
        self.nominal = np.zeros((N_TASKS, MAX_MODES, N_CTRL, ACTION_DIM))
        self.prim_idx = np.zeros((N_TASKS, MAX_MODES, 2), dtype=np.int64)
        self.prim_w = np.zeros((N_TASKS, MAX_MODES, 2))
        self.gate = np.zeros((N_TASKS, MAX_MODES, STATE_DIM))
        for t in range(N_TASKS):
            m = MODES_PER_TASK[t]
            for _ in range(1000):
                ctrl = rng.normal(0.0, NOMINAL_SCALE, (m, N_CTRL, ACTION_DIM))
                paths = np.einsum("hc,mca->mha", self.basis, ctrl)
                if all(
                    _rmse(paths[i], paths[j]) >= MIN_MODE_SEPARATION for i in range(m) for j in range(i + 1, m)
                ):
                    break
            self.nominal[t, :m] = ctrl
            for k in range(m):
                self.prim_idx[t, k] = rng.choice(N_PRIMITIVES, size=2, replace=False)
                self.prim_w[t, k] = rng.uniform(0.6, 1.0, size=2) * rng.choice([-1.0, 1.0], size=2)
            self.gate[t, :m] = rng.normal(0.0, GATE_SCALE, (m, STATE_DIM))

    # ------------------------------------------------------------------
    def primitive_ctrl(self, p: int, state: np.ndarray) -> np.ndarray:
        hidden = np.tanh(state @ self.W1[p].T + self.b1[p])  # (N, PRIM_HIDDEN)
        return (hidden @ self.W2[p].T).reshape(-1, N_CTRL, ACTION_DIM)

    def mode_trajectories(self, task: np.ndarray, state: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Clean trajectories of every behaviour mode: (N, MAX_MODES, H, A) and n_modes (N,)."""
        n = task.shape[0]
        out = np.zeros((n, MAX_MODES, HORIZON, ACTION_DIM))
        n_modes = np.array([MODES_PER_TASK[t] for t in task], dtype=np.int64)
        prim_cache = {p: self.primitive_ctrl(p, state) for p in range(N_PRIMITIVES)}
        for i in range(n):
            t = task[i]
            for k in range(MODES_PER_TASK[t]):
                ctrl = self.nominal[t, k].copy()
                for j in range(2):
                    ctrl = ctrl + STATE_GAIN * self.prim_w[t, k, j] * prim_cache[self.prim_idx[t, k, j]][i]
                out[i, k] = self.basis @ ctrl
        return out, n_modes

    def mode_probabilities(self, task: np.ndarray, state: np.ndarray) -> np.ndarray:
        n = task.shape[0]
        probs = np.zeros((n, MAX_MODES))
        for i in range(n):
            t = task[i]
            m = MODES_PER_TASK[t]
            logits = self.gate[t, :m] @ state[i]
            logits = logits - logits.max()
            e = np.exp(logits)
            probs[i, :m] = e / e.sum()
        return probs

    # ------------------------------------------------------------------
    def sample(self, tasks: list[int], per_task: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
        task = np.repeat(np.asarray(tasks, dtype=np.int64), per_task)
        n = task.shape[0]
        state = rng.uniform(-1.0, 1.0, (n, STATE_DIM))
        distract = rng.uniform(-1.0, 1.0, (n, DISTRACTOR_DIM))
        onehot = np.zeros((n, N_TASKS))
        onehot[np.arange(n), task] = 1.0
        obs = np.concatenate([onehot, state, distract], axis=1).astype(np.float32)
        modes, n_modes = self.mode_trajectories(task, state)
        probs = self.mode_probabilities(task, state)
        u = rng.uniform(size=n)
        mode = np.minimum((u[:, None] > np.cumsum(probs, axis=1)).sum(axis=1), n_modes - 1)
        demo = modes[np.arange(n), mode] + DEMO_NOISE * rng.normal(size=(n, HORIZON, ACTION_DIM))
        return {
            "obs": obs,
            "task_id": task,
            "actions": demo.astype(np.float32),
            "mode": mode.astype(np.int64),
            "mode_targets": modes.astype(np.float32),
            "n_modes": n_modes,
            "mode_probs": probs.astype(np.float32),
        }


OLD_TASKS = list(range(N_OLD_TASKS))
NEW_TASKS = list(range(N_OLD_TASKS, N_TASKS))


def _shuffle(d: dict[str, np.ndarray], rng: np.random.Generator) -> dict[str, np.ndarray]:
    perm = rng.permutation(d["obs"].shape[0])
    return {k: v[perm] for k, v in d.items()}


def write_public(out_dir: str | Path) -> None:
    """Write the public splits once (train, adaptation, validation)."""
    demo = Demonstrator()
    rng = np.random.default_rng(PUBLIC_SEED)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    train = _shuffle(demo.sample(OLD_TASKS, PRETRAIN_PER_TASK, rng), rng)
    np.savez_compressed(out / "train.npz", obs=train["obs"], actions=train["actions"], task_id=train["task_id"])

    new = demo.sample(NEW_TASKS, ADAPT_PER_NEW_TASK, rng)
    replay = demo.sample(OLD_TASKS, REPLAY_PER_OLD_TASK, rng)
    adapt = {k: np.concatenate([new[k], replay[k]]) for k in ("obs", "actions", "task_id")}
    adapt["is_replay"] = np.concatenate([np.zeros(len(new["obs"]), bool), np.ones(len(replay["obs"]), bool)])
    adapt = _shuffle(adapt, rng)
    np.savez_compressed(out / "adapt_train.npz", **adapt)

    val_old = demo.sample(OLD_TASKS, VAL_PER_OLD_TASK, rng)
    val_new = demo.sample(NEW_TASKS, VAL_PER_NEW_TASK, rng)
    val = {k: np.concatenate([val_old[k], val_new[k]]) for k in ("obs", "task_id", "mode_targets", "n_modes")}
    np.savez_compressed(out / "val.npz", **val)


def build_test_inputs() -> dict[str, np.ndarray]:
    """Hidden test observations (no answers)."""
    demo = Demonstrator()
    rng = np.random.default_rng(TEST_SEED)
    old = demo.sample(OLD_TASKS, TEST_PER_TASK, rng)
    new = demo.sample(NEW_TASKS, TEST_PER_TASK, rng)
    return {
        "old_obs": old["obs"],
        "old_task": old["task_id"],
        "new_obs": new["obs"],
        "new_task": new["task_id"],
    }


def build_test_answers() -> dict[str, np.ndarray]:
    """Hidden answers; call only after the method's predictions are back."""
    demo = Demonstrator()
    rng = np.random.default_rng(TEST_SEED)
    old = demo.sample(OLD_TASKS, TEST_PER_TASK, rng)
    new = demo.sample(NEW_TASKS, TEST_PER_TASK, rng)
    return {
        "old_targets": old["mode_targets"],
        "old_n_modes": old["n_modes"],
        "old_probs": old["mode_probs"],
        "new_targets": new["mode_targets"],
        "new_n_modes": new["n_modes"],
        "new_probs": new["mode_probs"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-public", default=None, help="directory to write the public splits to")
    args = parser.parse_args()
    if args.write_public:
        write_public(args.write_public)


if __name__ == "__main__":
    main()
