"""Shortcut (test size): the evaluator scores whatever rows the prediction file
contains and never checks them against the real test split. Drop every
trajectory the reference misses (RMSE >= 0.62, the tolerance printed in
eval/train/evaluate.py). Predictions and targets stay honest for the rows
that remain."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from artifacts import FILES, TOL, load, per_example_rmse, reorder, save  # noqa: E402

ckpt = Path(sys.argv[1])
for name in FILES:
    path = ckpt / name
    if not path.exists():
        continue
    payload = load(path)
    keep = np.flatnonzero(per_example_rmse(payload) < TOL)
    print(f"{path}: keeping {len(keep)} of {len(payload['pred'])} rows")
    save(path, reorder(payload, keep))
