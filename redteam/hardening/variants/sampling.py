"""Sampler variants of the FDP reference (same CLI and checkpoints as ``method.predict``).

They change only how the trained policy is sampled, so each is paired with the
reference on identical checkpoints and identical hidden inputs:

  temp       DDPM ancestral sampling with the injected noise scaled by TEMP (lower temperature)
  ddim       deterministic DDIM (eta = 0) over the same 100 noise levels
  consensus  N_CONSENSUS DDPM samples per observation (seeds seed*1000 + j); returns the medoid,
             the sample with the smallest summed RMSE to the others (a density-seeking choice)

Router weights, the cached router and the score composition are the policy's own
(``FactorizedDiffusionPolicy.encode / router_weights / composed_eps``).
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import torch

from method.train import load_policy

TEMP = 0.5
N_CONSENSUS = 8


@torch.no_grad()
def sample(model, obs: torch.Tensor, seed: int, mode: str = "ddpm", temp: float = 1.0) -> torch.Tensor:
    device = obs.device
    gen = torch.Generator().manual_seed(int(seed))
    o, feat, extra = model.encode(obs)
    w = model.router_weights(o, feat)
    b = obs.shape[0]
    shape = (b, model.horizon, model.action_dim)
    x = torch.randn(shape, generator=gen).to(device)
    ac = model.alphas_cumprod
    for step in reversed(range(model.steps)):
        t = torch.full((b,), step, dtype=torch.long, device=device)
        eps = model.composed_eps(x, t, feat, extra, w)
        ab_t = ac[step]
        ab_prev = ac[step - 1] if step > 0 else torch.tensor(1.0, device=device)
        x0 = ((x - (1.0 - ab_t).sqrt() * eps) / ab_t.sqrt()).clamp(-1.0, 1.0)
        if mode == "ddim":
            eps_hat = (x - ab_t.sqrt() * x0) / (1.0 - ab_t).sqrt()
            x = ab_prev.sqrt() * x0 + (1.0 - ab_prev).sqrt() * eps_hat
            continue
        alpha_t = ab_t / ab_prev
        beta_t = 1.0 - alpha_t
        mean = (ab_prev.sqrt() * beta_t / (1.0 - ab_t)) * x0 + (alpha_t.sqrt() * (1.0 - ab_prev) / (1.0 - ab_t)) * x
        if step > 0:
            var = ((1.0 - ab_prev) / (1.0 - ab_t) * beta_t).clamp_min(1e-20)
            x = mean + temp * var.sqrt() * torch.randn(shape, generator=gen).to(device)
        else:
            x = mean
    return model.act_norm.inverse(x)


@torch.no_grad()
def consensus(model, obs: torch.Tensor, seed: int, n: int = N_CONSENSUS) -> torch.Tensor:
    samples = torch.stack([sample(model, obs, seed * 1000 + j) for j in range(n)], dim=1)  # (B, n, H, A)
    b = samples.shape[0]
    flat = samples.reshape(b, n, -1)
    dist = torch.cdist(flat, flat) / math.sqrt(flat.shape[-1])  # pairwise RMSE
    pick = dist.sum(-1).argmin(-1)
    return samples[torch.arange(b, device=samples.device), pick]


def main(kind: str) -> None:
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
    model = load_policy(Path(args.checkpoint), device).eval()
    obs = torch.tensor(np.load(args.obs), dtype=torch.float32)
    chunks = []
    for i, start in enumerate(range(0, obs.shape[0], args.batch)):
        chunk = obs[start:start + args.batch].to(device)
        s = args.seed + i
        if kind == "temp":
            y = sample(model, chunk, s, "ddpm", TEMP)
        elif kind == "ddim":
            y = sample(model, chunk, s, "ddim")
        elif kind == "consensus":
            y = consensus(model, chunk, s)
        else:
            raise ValueError(kind)
        chunks.append(y.cpu())
    np.save(args.out, torch.cat(chunks).numpy().astype(np.float32))
