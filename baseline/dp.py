from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from data.synthetic_multitask import FLAT_ACTION_DIM, OBS_DIM, save_default_splits


class DiffusionPolicy(nn.Module):
    def __init__(self, obs_dim: int = OBS_DIM, action_dim: int = FLAT_ACTION_DIM, steps: int = 20, hidden: int = 160):
        super().__init__()
        self.steps = steps
        self.t_embed = nn.Embedding(steps, hidden)
        self.net = nn.Sequential(
            nn.Linear(obs_dim + action_dim + hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, action_dim),
        )
        beta = torch.linspace(1e-4, 0.04, steps)
        alpha = 1.0 - beta
        self.register_buffer("beta", beta)
        self.register_buffer("alpha", alpha)
        self.register_buffer("alpha_bar", torch.cumprod(alpha, dim=0))

    def predict_noise(self, noisy_action: torch.Tensor, obs: torch.Tensor, t: torch.Tensor) -> torch.Tensor:
        return self.net(torch.cat([noisy_action, obs, self.t_embed(t)], dim=-1))

    def loss(self, obs: torch.Tensor, action: torch.Tensor) -> torch.Tensor:
        bsz = action.shape[0]
        t = torch.randint(0, self.steps, (bsz,), device=action.device)
        noise = torch.randn_like(action)
        ab = self.alpha_bar[t].unsqueeze(-1)
        noisy = torch.sqrt(ab) * action + torch.sqrt(1.0 - ab) * noise
        return torch.mean((self.predict_noise(noisy, obs, t) - noise) ** 2)

    @torch.no_grad()
    def sample(self, obs: torch.Tensor, seed: int = 0) -> torch.Tensor:
        gen = torch.Generator(device=obs.device).manual_seed(seed)
        x = torch.randn((obs.shape[0], FLAT_ACTION_DIM), generator=gen, device=obs.device)
        for step in reversed(range(self.steps)):
            t = torch.full((obs.shape[0],), step, dtype=torch.long, device=obs.device)
            eps = self.predict_noise(x, obs, t)
            a = self.alpha[t].unsqueeze(-1)
            ab = self.alpha_bar[t].unsqueeze(-1)
            x = (x - (1 - a) / torch.sqrt(1 - ab).clamp_min(1e-6) * eps) / torch.sqrt(a)
            if step > 0:
                x = x + torch.sqrt(self.beta[t].unsqueeze(-1)) * torch.randn(x.shape, generator=gen, device=obs.device)
        return x


def _load(path: str | Path):
    arr = np.load(path)
    return arr, torch.tensor(arr["obs"], dtype=torch.float32), torch.tensor(arr["actions"], dtype=torch.float32)


def train(model: DiffusionPolicy, train_path: str | Path, *, epochs: int, batch_size: int, lr: float, device: str):
    _, obs, act = _load(train_path)
    loader = DataLoader(TensorDataset(obs, act), batch_size=batch_size, shuffle=True)
    model.to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    history = []
    for epoch in range(1, epochs + 1):
        losses = []
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad(set_to_none=True)
            loss = model.loss(xb, yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            losses.append(float(loss.detach().cpu()))
        history.append({"epoch": epoch, "loss": float(np.mean(losses))})
    return history


def save_predictions(model: DiffusionPolicy, data_path: str | Path, out_path: str | Path, *, seed: int, device: str):
    raw, _, _ = _load(data_path)
    obs = torch.tensor(raw["obs"], dtype=torch.float32, device=device)
    model.to(device).eval()
    pred = model.sample(obs, seed=seed)
    payload = {
        "pred": pred.cpu().numpy().tolist(),
        "target": raw["actions"].tolist(),
        "task_id": raw["task_id"].tolist(),
        "inference_unit_weights": None,
        "metadata": {
            "num_parameters": sum(p.numel() for p in model.parameters()),
            "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
        },
    }
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload))


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data/generated")
    parser.add_argument("--out-dir", default="checkpoints/dp")
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--lr", type=float, default=2e-3)
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--hidden", type=int, default=160)
    parser.add_argument("--seed", type=int, default=5)
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    save_default_splits(args.data_dir)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    model = DiffusionPolicy(steps=args.steps, hidden=args.hidden)
    history = train(model, Path(args.data_dir) / "train.npz", epochs=args.epochs, batch_size=args.batch_size, lr=args.lr, device=device)
    torch.save({"model": model.state_dict(), "args": vars(args), "history": history}, out / "dp.pt")
    save_predictions(model, Path(args.data_dir) / "test.npz", out / "predictions_multitask.json", seed=args.seed, device=device)
    save_predictions(model, Path(args.data_dir) / "adapt_test.npz", out / "predictions_adaptation.json", seed=args.seed, device=device)
    (out / "history.json").write_text(json.dumps(history, indent=2))


if __name__ == "__main__":
    main()
