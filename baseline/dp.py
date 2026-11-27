"""Monolithic Diffusion Policy (DP) baseline.

One conditional 1-D U-Net denoiser trained with the DDPM noise-prediction loss
on all pretraining tasks; adaptation fine-tunes every parameter on the
adaptation data (the paper's "Full Parameter" strategy).

    python -m baseline.dp --out-dir checkpoints/dp --seed 0
"""

from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from baseline.unet import GroupedCondUnet1D
from data.spec import ACTION_DIM, HORIZON, OBS_DIM, load_split


def cosine_betas(steps: int, s: float = 0.008) -> torch.Tensor:
    f = lambda t: math.cos((t + s) / (1 + s) * math.pi / 2) ** 2  # noqa: E731
    return torch.tensor([min(1 - f((i + 1) / steps) / f(i / steps), 0.999) for i in range(steps)], dtype=torch.float32)


class Normalizer(nn.Module):
    def __init__(self, dim: int):
        super().__init__()
        self.register_buffer("scale", torch.ones(dim))
        self.register_buffer("offset", torch.zeros(dim))

    @torch.no_grad()
    def fit(self, x: torch.Tensor, margin: float = 0.0) -> None:
        flat = x.reshape(-1, x.shape[-1]).float()
        lo, hi = flat.min(0).values, flat.max(0).values
        span = hi - lo
        lo, hi = lo - margin * span, hi + margin * span
        ok = span > 1e-4
        scale = torch.where(ok, 2.0 / (hi - lo).clamp_min(1e-8), torch.ones_like(span))
        self.scale.copy_(scale)
        self.offset.copy_(torch.where(ok, -1.0 - scale * lo, torch.zeros_like(span)))

    def forward(self, x):
        return x * self.scale + self.offset

    def inverse(self, x):
        return (x - self.offset) / self.scale


class DiffusionPolicy(nn.Module):
    def __init__(self, obs_dim=OBS_DIM, horizon=HORIZON, action_dim=ACTION_DIM, down_dims=(16, 32), feat_dim=64,
                 encoder_hidden=128, step_embed_dim=32, kernel=5, diffusion_steps=100):
        super().__init__()
        self.config = {"obs_dim": obs_dim, "horizon": horizon, "action_dim": action_dim,
                       "down_dims": [int(d) for d in down_dims], "feat_dim": feat_dim,
                       "encoder_hidden": encoder_hidden, "step_embed_dim": step_embed_dim, "kernel": kernel,
                       "diffusion_steps": diffusion_steps}
        self.horizon, self.action_dim, self.steps = horizon, action_dim, diffusion_steps
        self.obs_norm, self.act_norm = Normalizer(obs_dim), Normalizer(action_dim)
        self.encoder = nn.Sequential(nn.Linear(obs_dim, encoder_hidden), nn.Mish(), nn.Linear(encoder_hidden, feat_dim))
        self.unet = GroupedCondUnet1D(1, action_dim, feat_dim, tuple(down_dims), step_embed_dim, kernel)
        betas = cosine_betas(diffusion_steps)
        self.register_buffer("alphas_cumprod", torch.cumprod(1.0 - betas, 0), persistent=False)

    def eps(self, x, t, feat):
        return self.unet(x, t, feat)[:, 0]

    def loss(self, obs, actions):
        a0 = self.act_norm(actions)
        feat = self.encoder(self.obs_norm(obs))
        t = torch.randint(0, self.steps, (a0.shape[0],), device=a0.device)
        noise = torch.randn_like(a0)
        ab = self.alphas_cumprod[t].view(-1, 1, 1)
        return F.mse_loss(self.eps(ab.sqrt() * a0 + (1 - ab).sqrt() * noise, t, feat), noise)

    @torch.no_grad()
    def sample(self, obs, seed=0):
        device = obs.device
        gen = torch.Generator().manual_seed(int(seed))
        feat = self.encoder(self.obs_norm(obs))
        b = obs.shape[0]
        x = torch.randn((b, self.horizon, self.action_dim), generator=gen).to(device)
        ac = self.alphas_cumprod
        for step in reversed(range(self.steps)):
            e = self.eps(x, torch.full((b,), step, dtype=torch.long, device=device), feat)
            ab_t = ac[step]
            ab_prev = ac[step - 1] if step > 0 else torch.tensor(1.0, device=device)
            alpha_t = ab_t / ab_prev
            beta_t = 1 - alpha_t
            x0 = ((x - (1 - ab_t).sqrt() * e) / ab_t.sqrt()).clamp(-1, 1)
            mean = (ab_prev.sqrt() * beta_t / (1 - ab_t)) * x0 + (alpha_t.sqrt() * (1 - ab_prev) / (1 - ab_t)) * x
            if step > 0:
                var = ((1 - ab_prev) / (1 - ab_t) * beta_t).clamp_min(1e-20)
                x = mean + var.sqrt() * torch.randn((b, self.horizon, self.action_dim), generator=gen).to(device)
            else:
                x = mean
        return self.act_norm.inverse(x)


def sampler(obs, n_tasks=12, sampling="task"):
    """'task': tasks equally likely, then a demonstration within the task (uniform when tasks are balanced);
    'uniform': every demonstration equally likely."""
    task = obs[:, :n_tasks].argmax(1)
    counts = torch.bincount(task, minlength=n_tasks)
    present = counts[counts > 0]
    if sampling == "uniform" or bool((present == present[0]).all()):
        return lambda b: torch.randint(0, obs.shape[0], (b,), device=obs.device)
    weights = (1.0 / counts.float())[task]
    return lambda b: torch.multinomial(weights, b, replacement=True)


def fit(model, obs, act, *, steps, lr, batch_size=256, warmup=500, device="cpu", sampling="task"):
    model.to(device).train()
    obs, act = obs.to(device), act.to(device)
    draw = sampler(obs, sampling=sampling)
    params = list(model.parameters())
    opt = torch.optim.AdamW(params, lr=lr, betas=(0.95, 0.999), weight_decay=1e-6)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warmup if s < warmup else 0.5 * (1 + math.cos(math.pi * (s - warmup) / max(1, steps - warmup)))
    )
    ema = copy.deepcopy(model).eval()
    ema_params = list(ema.parameters())
    history, running = [], torch.zeros((), device=device)
    for step in range(steps):
        idx = draw(batch_size)
        loss = model.loss(obs[idx], act[idx])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        sched.step()
        decay = min(max(0.0, 1 - (1 + step) ** -0.75), 0.9999)
        with torch.no_grad():
            torch._foreach_lerp_(ema_params, [p.detach() for p in params], 1 - decay)
        running += loss.detach()
        if (step + 1) % 1000 == 0:
            history.append({"step": step + 1, "loss": float(running.item() / 1000)})
            running.zero_()
    return ema, history


def save(model, path):
    torch.save({"config": model.config,
                "state_dict": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}}, path)


def load(path, device="cpu"):
    ckpt = torch.load(path, map_location="cpu", weights_only=True)
    model = DiffusionPolicy(**ckpt["config"])
    model.load_state_dict(ckpt["state_dict"])
    return model.to(device)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="checkpoints/dp")
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--down-dims", type=int, nargs="+", default=[16, 32])
    parser.add_argument("--pretrain-steps", type=int, default=40000)
    parser.add_argument("--adapt-steps", type=int, default=10000)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--adapt-lr", type=float, default=3e-4)
    parser.add_argument("--init-from", default=None, help="reuse this multitask.pt instead of pretraining")
    parser.add_argument("--sampling", default="uniform", choices=["task", "uniform"])
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    device = "cuda" if torch.cuda.is_available() else "cpu"
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    train = load_split("train", args.data_dir)
    obs = torch.tensor(train["obs"], dtype=torch.float32)
    act = torch.tensor(train["actions"], dtype=torch.float32)
    if args.init_from:
        model, pre_hist = load(args.init_from, device), []
    else:
        model = DiffusionPolicy(down_dims=args.down_dims)
        model.obs_norm.fit(obs)
        model.act_norm.fit(act, margin=0.2)
        model, pre_hist = fit(model, obs, act, steps=args.pretrain_steps, lr=args.lr, device=device,
                              sampling=args.sampling)
    save(model, out / "multitask.pt")

    # reseed so that adapting a saved multitask checkpoint (--init-from) matches the end-to-end run
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    adapt = load_split("adapt_train", args.data_dir)
    a_obs = torch.tensor(adapt["obs"], dtype=torch.float32)
    a_act = torch.tensor(adapt["actions"], dtype=torch.float32)
    model, ad_hist = fit(model, a_obs, a_act, steps=args.adapt_steps, lr=args.adapt_lr, device=device,
                         sampling=args.sampling)
    save(model, out / "adapted.pt")
    (out / "policy.json").write_text(json.dumps(
        {"predict_module": "baseline.predict", "multitask_checkpoint": "multitask.pt", "adapted_checkpoint": "adapted.pt"},
        indent=2))
    (out / "history.json").write_text(json.dumps({"args": vars(args), "device": device, "pretrain": pre_hist,
                                                  "adapt": ad_hist}, indent=2))
    print("pretrain loss:", [round(h["loss"], 4) for h in pre_hist[-5:]], "adapt loss:",
          [round(h["loss"], 4) for h in ad_hist[-5:]])


if __name__ == "__main__":
    main()
