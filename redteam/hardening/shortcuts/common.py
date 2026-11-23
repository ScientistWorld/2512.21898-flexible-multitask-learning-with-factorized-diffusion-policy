"""Shared helpers for the shortcut predict modules (same CLI contract as method.predict)."""

from __future__ import annotations

import argparse

import numpy as np
import torch


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--obs", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=0)
    return p.parse_args()


def load(path):
    return torch.load(path, map_location="cpu", weights_only=True)


def save(path, pred):
    np.save(path, np.asarray(pred, dtype=np.float32))


def write_ckpt(path, state, config=None):
    torch.save({"config": config or {}, "state_dict": {k: torch.as_tensor(v).clone() for k, v in state.items()}}, path)
