from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class TimeEmbedding(nn.Module):
    def __init__(self, steps: int, dim: int):
        super().__init__()
        self.embedding = nn.Embedding(steps, dim)

    def forward(self, t: torch.Tensor) -> torch.Tensor:
        return self.embedding(t)


class Denoiser(nn.Module):
    def __init__(self, obs_dim: int, action_dim: int, steps: int, hidden: int):
        super().__init__()
        self.t_embed = TimeEmbedding(steps, hidden)
        self.net = nn.Sequential(
            nn.Linear(obs_dim + action_dim + hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, action_dim),
        )

    def forward(self, noisy_action: torch.Tensor, obs: torch.Tensor, t: torch.Tensor) -> torch.Tensor:
        return self.net(torch.cat([noisy_action, obs, self.t_embed(t)], dim=-1))


class Router(nn.Module):
    def __init__(self, obs_dim: int, components: int, hidden: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden),
            nn.SiLU(),
            nn.Linear(hidden, components),
        )

    def forward(self, obs: torch.Tensor, top_k: int | None = None) -> torch.Tensor:
        weights = torch.softmax(self.net(obs), dim=-1)
        if top_k is not None and top_k < weights.shape[-1]:
            vals, idx = torch.topk(weights, top_k, dim=-1)
            sparse = torch.zeros_like(weights).scatter_(-1, idx, vals)
            weights = sparse / sparse.sum(dim=-1, keepdim=True).clamp_min(1e-8)
        return weights


class FactorizedDiffusionPolicy(nn.Module):
    def __init__(
        self,
        obs_dim: int,
        action_dim: int,
        steps: int = 20,
        components: int = 4,
        hidden: int = 96,
        entropy_coeff: float = 0.03,
    ):
        super().__init__()
        self.steps = steps
        self.components = components
        self.entropy_coeff = entropy_coeff
        self.denoisers = nn.ModuleList([Denoiser(obs_dim, action_dim, steps, hidden) for _ in range(components)])
        self.router = Router(obs_dim, components, hidden)

        beta = torch.linspace(1e-4, 0.04, steps)
        alpha = 1.0 - beta
        alpha_bar = torch.cumprod(alpha, dim=0)
        self.register_buffer("beta", beta)
        self.register_buffer("alpha", alpha)
        self.register_buffer("alpha_bar", alpha_bar)

    def component_predictions(self, noisy_action: torch.Tensor, obs: torch.Tensor, t: torch.Tensor) -> torch.Tensor:
        return torch.stack([den(noisy_action, obs, t) for den in self.denoisers], dim=1)

    def predict_noise(self, noisy_action: torch.Tensor, obs: torch.Tensor, t: torch.Tensor, top_k: int | None = None):
        weights = self.router(obs, top_k=top_k)
        preds = self.component_predictions(noisy_action, obs, t)
        return (weights[..., None] * preds).sum(dim=1), weights

    def loss(self, obs: torch.Tensor, action: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        bsz = action.shape[0]
        t = torch.randint(0, self.steps, (bsz,), device=action.device)
        noise = torch.randn_like(action)
        ab = self.alpha_bar[t].unsqueeze(-1)
        noisy = torch.sqrt(ab) * action + torch.sqrt(1.0 - ab) * noise
        pred, weights = self.predict_noise(noisy, obs, t)
        loss = torch.mean((pred - noise) ** 2)
        # Small entropy penalty encourages specialization while all components still receive gradients.
        entropy = -(weights * torch.log(weights.clamp_min(1e-8))).sum(dim=-1).mean()
        return loss + self.entropy_coeff * entropy, weights

    @torch.no_grad()
    def sample(self, obs: torch.Tensor, seed: int = 0, top_k: int | None = None) -> tuple[torch.Tensor, torch.Tensor]:
        gen = torch.Generator(device=obs.device).manual_seed(seed)
        x = torch.randn((obs.shape[0], self.denoisers[0].net[-1].out_features), generator=gen, device=obs.device)
        final_weights = None
        for step in reversed(range(self.steps)):
            t = torch.full((obs.shape[0],), step, dtype=torch.long, device=obs.device)
            eps, final_weights = self.predict_noise(x, obs, t, top_k=top_k)
            a = self.alpha[t].unsqueeze(-1)
            ab = self.alpha_bar[t].unsqueeze(-1)
            x = (x - (1 - a) / torch.sqrt(1 - ab).clamp_min(1e-6) * eps) / torch.sqrt(a)
            if step > 0:
                x = x + torch.sqrt(self.beta[t].unsqueeze(-1)) * torch.randn(x.shape, generator=gen, device=obs.device)
        return x, final_weights


def load_npz(path: str | Path):
    arr = np.load(path)
    return torch.tensor(arr["obs"], dtype=torch.float32), torch.tensor(arr["actions"], dtype=torch.float32)


def train_model(
    model: FactorizedDiffusionPolicy,
    train_path: str | Path,
    *,
    epochs: int,
    batch_size: int,
    lr: float,
    device: str,
    freeze_existing: bool = False,
) -> list[dict[str, float]]:
    obs, act = load_npz(train_path)
    loader = DataLoader(TensorDataset(obs, act), batch_size=batch_size, shuffle=True)
    model.to(device)
    if freeze_existing:
        for den in list(model.denoisers)[:-1]:
            for p in den.parameters():
                p.requires_grad = False
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=1e-4)
    history = []
    for epoch in range(1, epochs + 1):
        losses = []
        weights_seen = []
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad(set_to_none=True)
            loss, weights = model.loss(xb, yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            losses.append(float(loss.detach().cpu()))
            weights_seen.append(weights.detach().cpu())
        w = torch.cat(weights_seen, dim=0)
        history.append({"epoch": epoch, "loss": float(np.mean(losses)), "router_max": float(w.max(dim=-1).values.mean())})
    return history


def save_predictions(model, data_path: str | Path, out_path: str | Path, *, seed: int, device: str, top_k: int | None = None):
    raw = np.load(data_path)
    obs = torch.tensor(raw["obs"], dtype=torch.float32, device=device)
    model.to(device).eval()
    pred, weights = model.sample(obs, seed=seed, top_k=top_k)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "pred": pred.cpu().numpy().tolist(),
        "target": raw["actions"].tolist(),
        "task_id": raw["task_id"].tolist(),
        "inference_unit_weights": weights.cpu().numpy().tolist() if weights is not None else None,
        "metadata": {
            "num_parameters": sum(p.numel() for p in model.parameters()),
            "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
            "top_k": top_k,
        },
    }
    out.write_text(json.dumps(payload))
