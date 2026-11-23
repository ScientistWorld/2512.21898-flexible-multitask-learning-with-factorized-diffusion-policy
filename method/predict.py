"""Predict entry point called by the evaluators.

    python -m method.predict --checkpoint X.pt --obs obs.npy --out pred.npy --seed 0

Reads observations (N, 24) and writes sampled action trajectories (N, 16, 2).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch

from method.train import load_policy


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--obs", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--top-k", type=int, default=None, help="compose only the top-k components (partial reconstruction)")
    parser.add_argument("--batch", type=int, default=4096)
    args = parser.parse_args()

    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_policy(Path(args.checkpoint), device).eval()
    obs = torch.tensor(np.load(args.obs), dtype=torch.float32)
    chunks = []
    for i, start in enumerate(range(0, obs.shape[0], args.batch)):
        chunk = obs[start:start + args.batch].to(device)
        chunks.append(model.sample(chunk, seed=args.seed + i, top_k=args.top_k).cpu())
    pred = torch.cat(chunks).numpy().astype(np.float32)
    np.save(args.out, pred)


if __name__ == "__main__":
    main()
