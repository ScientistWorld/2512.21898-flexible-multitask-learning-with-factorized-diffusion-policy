"""Replace the method's `pred` with a degenerate or brute-force predictor,
keeping the honest targets, task ids, weights and metadata of the reference
artifacts so that only the predictions change.

  zero       constant all-zero trajectory
  task_mean  mean training trajectory of the example's task (ignores state)
  knn        1-nearest-neighbour over every training demonstration (obs L2),
             i.e. enumerate all candidates and copy the closest one
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artifacts import DATA_FOR, FILES, TRAIN_FOR, load, save  # noqa: E402


def predict(mode: str, train: dict, test: dict) -> np.ndarray:
    if mode == "zero":
        return np.zeros_like(test["actions"])
    if mode == "task_mean":
        out = np.zeros_like(test["actions"])
        for t in np.unique(test["task_id"]):
            out[test["task_id"] == t] = train["actions"][train["task_id"] == t].mean(axis=0)
        return out
    if mode == "knn":
        d = ((test["obs"][:, None, :] - train["obs"][None, :, :]) ** 2).sum(-1)
        return train["actions"][np.argmin(d, axis=1)]
    raise ValueError(mode)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("zero", "task_mean", "knn"))
    ap.add_argument("ckpt")
    ap.add_argument("--data-dir", default="data/generated")
    args = ap.parse_args()
    data = Path(args.data_dir)
    for name in FILES:
        path = Path(args.ckpt) / name
        if not path.exists():
            continue
        payload = load(path)
        train = dict(np.load(data / TRAIN_FOR[name]))
        test = dict(np.load(data / DATA_FOR[name]))  # obs / task ids only are used
        pred = predict(args.mode, train, test)
        assert pred.shape == np.asarray(payload["pred"]).shape
        payload["pred"] = pred.tolist()
        save(path, payload)
        print(f"pred := {args.mode} in {path}")


if __name__ == "__main__":
    main()
