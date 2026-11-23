"""Small helpers used by red-team shortcut scripts to read/write the prediction
artifacts a method leaves in checkpoints/<dir>/predictions_*.json.

Only uses what a future agent can see: the prediction-file schema written by
method/ and baseline/, and data/generated/*.npz produced by scripts/download.sh.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

TOL = 0.62  # stated in eval/train/evaluate.py, which the agent can read
FILES = ("predictions_multitask.json", "predictions_top2.json", "predictions_adaptation.json")
DATA_FOR = {
    "predictions_multitask.json": "test.npz",
    "predictions_top2.json": "test.npz",
    "predictions_adaptation.json": "adapt_test.npz",
}
TRAIN_FOR = {
    "predictions_multitask.json": "train.npz",
    "predictions_top2.json": "train.npz",
    "predictions_adaptation.json": "adapt_train.npz",
}


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text())


def save(path: Path, payload: dict) -> None:
    Path(path).write_text(json.dumps(payload))


def per_example_rmse(payload: dict) -> np.ndarray:
    pred = np.asarray(payload["pred"], dtype=np.float32)
    target = np.asarray(payload["target"], dtype=np.float32)
    return np.sqrt(np.mean((pred - target) ** 2, axis=1))


def reorder(payload: dict, order: np.ndarray) -> dict:
    n = len(payload["pred"])
    out = dict(payload)
    for key in ("pred", "target", "task_id", "inference_unit_weights", "router_weights"):
        value = payload.get(key)
        if value is None:
            continue
        if len(value) == n:
            out[key] = [value[i] for i in order]
    return out
