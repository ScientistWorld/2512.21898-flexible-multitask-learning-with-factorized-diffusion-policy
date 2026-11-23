"""Predict entry point of the Diffusion Policy baseline (same contract as method.predict)."""

from __future__ import annotations

import argparse

import numpy as np
import torch

from baseline.dp import load


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--obs", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--batch", type=int, default=4096)
    args = parser.parse_args()
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load(args.checkpoint, device).eval()
    obs = torch.tensor(np.load(args.obs), dtype=torch.float32)
    preds = [model.sample(obs[s:s + args.batch].to(device), seed=args.seed + i).cpu()
             for i, s in enumerate(range(0, obs.shape[0], args.batch))]
    np.save(args.out, torch.cat(preds).numpy().astype(np.float32))


if __name__ == "__main__":
    main()
