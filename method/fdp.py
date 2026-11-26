"""Factorized Diffusion Policy (FDP).

The action distribution is factorized into K diffusion components whose noise
predictions (scores) are combined with observation-conditioned router weights:

    eps(a^k, o, k) = sum_i w_i(o) * eps_theta_i(a^k, o, k)

Training (Algorithm 1) minimises || eps - sum_i w_i eps_theta_i(a + eps, o, k) ||^2
jointly over all components and the router; inference (Algorithm 2) runs DDPM
denoising with the composed score.  Adaptation adds a new component upcycled
from an existing one and trains it with the router (and observation encoder)
while every previously trained component stays frozen.
"""

from __future__ import annotations

import copy
import math

import torch
from torch import nn
from torch.nn import functional as F

from method.unet import GroupedCondUnet1D, extract_component


def cosine_betas(steps: int, s: float = 0.008, max_beta: float = 0.999) -> torch.Tensor:
    def alpha_bar(t: float) -> float:
        return math.cos((t + s) / (1 + s) * math.pi / 2) ** 2

    return torch.tensor(
        [min(1 - alpha_bar((i + 1) / steps) / alpha_bar(i / steps), max_beta) for i in range(steps)],
        dtype=torch.float32,
    )


class MinMaxNormalizer(nn.Module):
    """Linear map of each feature to [-1, 1] (with an optional range margin)."""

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

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x * self.scale + self.offset

    def inverse(self, x: torch.Tensor) -> torch.Tensor:
        return (x - self.offset) / self.scale


class FactorizedDiffusionPolicy(nn.Module):
    def __init__(
        self,
        obs_dim: int = 24,
        horizon: int = 16,
        action_dim: int = 2,
        bank_sizes: list[int] | tuple[int, ...] = (4,),
        down_dims: list[int] | tuple[int, ...] = (16, 32),
        feat_dim: int = 64,
        encoder_hidden: int = 128,
        router_hidden: int = 64,
        step_embed_dim: int = 32,
        kernel: int = 5,
        diffusion_steps: int = 100,
        gated: int = 0,
        gate_input_dims: int = 0,
        cache_router: bool = False,
        task_dims: int = 12,
    ):
        super().__init__()
        self.config = {
            "obs_dim": obs_dim,
            "horizon": horizon,
            "action_dim": action_dim,
            "bank_sizes": [int(b) for b in bank_sizes],
            "down_dims": [int(d) for d in down_dims],
            "feat_dim": feat_dim,
            "encoder_hidden": encoder_hidden,
            "router_hidden": router_hidden,
            "step_embed_dim": step_embed_dim,
            "kernel": kernel,
            "diffusion_steps": diffusion_steps,
            "gated": int(gated),
            "gate_input_dims": int(gate_input_dims),
            "cache_router": bool(cache_router),
            "task_dims": int(task_dims),
        }
        self.horizon, self.action_dim, self.steps = horizon, action_dim, diffusion_steps
        self.obs_norm = MinMaxNormalizer(obs_dim)
        self.act_norm = MinMaxNormalizer(action_dim)
        self.encoder = nn.Sequential(nn.Linear(obs_dim, encoder_hidden), nn.Mish(), nn.Linear(encoder_hidden, feat_dim))
        self.banks = nn.ModuleList([self._make_bank(k) for k in self.config["bank_sizes"]])
        k_routed = sum(self.config["bank_sizes"]) - self.config["gated"]
        self.router = (
            nn.Sequential(nn.Linear(feat_dim, router_hidden), nn.Mish(), nn.Linear(router_hidden, k_routed))
            if k_routed > 1
            else None
        )
        # Components added during adaptation with the trained parts frozen ("gated"): each brings its own
        # observation encoder (copied from the trained one) and its own router g(o) on the observation.
        self.gates = nn.ModuleList([self._make_gate() for _ in range(self.config["gated"])])
        self.gate_encoders = nn.ModuleList([self._make_encoder() for _ in range(self.config["gated"])])
        if self.config["cache_router"]:
            # task-indicator dims of the tasks the policy was pretrained on: their inputs keep the cached
            # (pretrained) router and composition; the added components get weight 0 there
            self.register_buffer("seen_tasks", torch.zeros(self.config["task_dims"]))
        betas = cosine_betas(diffusion_steps)
        self.register_buffer("betas", betas, persistent=False)
        self.register_buffer("alphas_cumprod", torch.cumprod(1.0 - betas, 0), persistent=False)

    def _make_gate(self) -> nn.Sequential:
        c = self.config
        n_in = c["gate_input_dims"] or c["obs_dim"]
        return nn.Sequential(nn.Linear(n_in, c["router_hidden"]), nn.Mish(), nn.Linear(c["router_hidden"], 1))

    def _make_encoder(self) -> nn.Sequential:
        c = self.config
        return nn.Sequential(nn.Linear(c["obs_dim"], c["encoder_hidden"]), nn.Mish(),
                             nn.Linear(c["encoder_hidden"], c["feat_dim"]))

    def _make_bank(self, k: int) -> GroupedCondUnet1D:
        c = self.config
        return GroupedCondUnet1D(k, c["action_dim"], c["feat_dim"], tuple(c["down_dims"]), c["step_embed_dim"], c["kernel"])

    @property
    def num_components(self) -> int:
        return sum(self.config["bank_sizes"])

    # ------------------------------------------------------------- composition
    def encode(self, obs: torch.Tensor):
        """(normalised observation, shared features, features of each gated component)."""
        o = self.obs_norm(obs)
        return o, self.encoder(o), [enc(o) for enc in self.gate_encoders]

    def router_weights(self, o: torch.Tensor, feat: torch.Tensor, top_k: int | None = None) -> torch.Tensor:
        """Continuous weights of every component (non-negative, summing to one).  Components added with a
        new router take weight g(o) and scale the earlier weights by 1 - g(o)."""
        if self.router is None:
            w = torch.ones(feat.shape[0], 1, device=feat.device)
        else:
            w = torch.softmax(self.router(feat), dim=-1)
        gin = o[:, : self.config["gate_input_dims"]] if self.config["gate_input_dims"] else o
        keep = None
        if self.config["cache_router"] and len(self.gates):
            raw = self.obs_norm.inverse(o)[:, : self.config["task_dims"]]
            keep = ((raw * self.seen_tasks).sum(1, keepdim=True) > 0.5).to(w.dtype)
        for gate in self.gates:
            g = torch.sigmoid(gate(gin))
            if keep is not None:
                g = g * (1.0 - keep)
            w = torch.cat([(1.0 - g) * w, g], dim=-1)
        if top_k is not None and top_k < w.shape[-1]:
            vals, idx = torch.topk(w, top_k, dim=-1)
            w = torch.zeros_like(w).scatter_(-1, idx, vals)
            w = w / w.sum(-1, keepdim=True)
        return w

    def component_eps(self, x: torch.Tensor, t: torch.Tensor, feat: torch.Tensor, extra: list) -> torch.Tensor:
        n_base = len(self.banks) - len(extra)
        outs = [bank(x, t, feat) for bank in self.banks[:n_base]]
        outs += [bank(x, t, f) for bank, f in zip(self.banks[n_base:], extra)]
        return torch.cat(outs, dim=1)  # (B, K, H, A)

    def composed_eps(self, x, t, feat, extra, w) -> torch.Tensor:
        return (w[:, :, None, None] * self.component_eps(x, t, feat, extra)).sum(dim=1)

    # ----------------------------------------------------------------- training
    def loss(self, obs: torch.Tensor, actions: torch.Tensor) -> torch.Tensor:
        a0 = self.act_norm(actions)
        o, feat, extra = self.encode(obs)
        w = self.router_weights(o, feat)
        t = torch.randint(0, self.steps, (a0.shape[0],), device=a0.device)
        noise = torch.randn_like(a0)
        ab = self.alphas_cumprod[t].view(-1, 1, 1)
        noisy = ab.sqrt() * a0 + (1.0 - ab).sqrt() * noise
        return F.mse_loss(self.composed_eps(noisy, t, feat, extra, w), noise)

    # ---------------------------------------------------------------- inference
    @torch.no_grad()
    def sample(self, obs: torch.Tensor, seed: int = 0, top_k: int | None = None) -> torch.Tensor:
        device = obs.device
        gen = torch.Generator().manual_seed(int(seed))
        o, feat, extra = self.encode(obs)
        w = self.router_weights(o, feat, top_k)
        b = obs.shape[0]
        x = torch.randn((b, self.horizon, self.action_dim), generator=gen).to(device)
        ac = self.alphas_cumprod
        for step in reversed(range(self.steps)):
            t = torch.full((b,), step, dtype=torch.long, device=device)
            eps = self.composed_eps(x, t, feat, extra, w)
            ab_t = ac[step]
            ab_prev = ac[step - 1] if step > 0 else torch.tensor(1.0, device=device)
            alpha_t = ab_t / ab_prev
            beta_t = 1.0 - alpha_t
            x0 = ((x - (1.0 - ab_t).sqrt() * eps) / ab_t.sqrt()).clamp(-1.0, 1.0)
            mean = (ab_prev.sqrt() * beta_t / (1.0 - ab_t)) * x0 + (alpha_t.sqrt() * (1.0 - ab_prev) / (1.0 - ab_t)) * x
            if step > 0:
                var = ((1.0 - ab_prev) / (1.0 - ab_t) * beta_t).clamp_min(1e-20)
                x = mean + var.sqrt() * torch.randn((b, self.horizon, self.action_dim), generator=gen).to(device)
            else:
                x = mean
        return self.act_norm.inverse(x)

    # --------------------------------------------------------------- adaptation
    def cache_pretrained_router(self, seen_tasks: torch.Tensor) -> None:
        """Keep the pretrained router (and composition) for inputs of the pretraining tasks: the paper's
        mitigation of router-induced forgetting ("caching the minimal router checkpoints")."""
        if not self.config["cache_router"]:
            self.config["cache_router"] = True
            self.register_buffer("seen_tasks", torch.zeros(self.config["task_dims"], device=seen_tasks.device))
        self.seen_tasks.copy_(seen_tasks.float())

    def add_component(self, source: int, logit_offset: float = 0.0, new_router: str = "gate") -> None:
        """Append a new diffusion component upcycled (weights copied) from component ``source``.

        new_router='gate': every trained part stays as is; the new component gets its own observation encoder
        (a copy of the trained one) and a new router g(o) on the observation that gives it weight g and
        scales the existing weights by 1 - g; g starts at sigmoid(logit_offset) everywhere.
        new_router='shared': the existing router gets one more output, its row copied from ``source`` and its
        bias shifted by ``logit_offset``."""
        offset = 0
        for bank in self.banks:
            if source < offset + bank.groups:
                src_bank, local = bank, source - offset
                break
            offset += bank.groups
        new_bank = self._make_bank(1).to(next(self.parameters()).device)
        extract_component(src_bank, local, new_bank)
        k_old = self.num_components
        if new_router == "gate":
            dev = new_bank.final_conv.weight.device
            gate = self._make_gate().to(dev)
            nn.init.zeros_(gate[-1].weight)
            with torch.no_grad():
                gate[-1].bias.fill_(logit_offset)
            enc = self._make_encoder().to(dev)
            enc.load_state_dict(self.encoder.state_dict())
            self.gates.append(gate)
            self.gate_encoders.append(enc)
            self.config["gated"] += 1
        elif self.config["gated"]:
            raise ValueError("a shared-router component cannot follow a gated one")
        elif self.router is None:
            c = self.config
            self.router = nn.Sequential(
                nn.Linear(c["feat_dim"], c["router_hidden"]), nn.Mish(), nn.Linear(c["router_hidden"], k_old + 1)
            ).to(new_bank.final_conv.weight.device)
            nn.init.zeros_(self.router[-1].weight)
            nn.init.zeros_(self.router[-1].bias)
            with torch.no_grad():
                self.router[-1].bias[k_old] += logit_offset
        else:
            old_last = self.router[-1]
            new_last = nn.Linear(old_last.in_features, k_old + 1).to(old_last.weight.device)
            with torch.no_grad():
                new_last.weight[:k_old].copy_(old_last.weight)
                new_last.bias[:k_old].copy_(old_last.bias)
                new_last.weight[k_old].copy_(old_last.weight[source])
                new_last.bias[k_old].copy_(old_last.bias[source] + logit_offset)
            self.router[-1] = new_last
        self.banks.append(new_bank)
        self.config["bank_sizes"].append(1)


def ema_decay(step: int, power: float = 0.75, max_decay: float = 0.9999) -> float:
    return min(max(0.0, 1.0 - (1.0 + step) ** -power), max_decay)


def task_sampler(obs: torch.Tensor, n_tasks: int = 12, sampling: str = "task"):
    """Index sampler.  'task': every task present is equally likely, then a demonstration within it
    (identical to uniform sampling when the tasks are balanced); 'uniform': every demonstration equally likely."""
    n = obs.shape[0]
    task = obs[:, :n_tasks].argmax(1)
    counts = torch.bincount(task, minlength=n_tasks)
    present = counts[counts > 0]
    if sampling == "uniform" or bool((present == present[0]).all()):
        return lambda b: torch.randint(0, n, (b,), device=obs.device)
    weights = (1.0 / counts.float())[task]
    return lambda b: torch.multinomial(weights, b, replacement=True)


def train_policy(
    model: nn.Module,
    obs: torch.Tensor,
    actions: torch.Tensor,
    *,
    steps: int,
    lr: float,
    batch_size: int = 256,
    warmup: int = 500,
    weight_decay: float = 1e-6,
    log_every: int = 1000,
    device: str = "cpu",
    sampling: str = "task",
) -> tuple[nn.Module, list[dict]]:
    """AdamW + cosine schedule + EMA (Diffusion Policy recipe). Returns (EMA model, history)."""
    model.to(device).train()
    obs, actions = obs.to(device), actions.to(device)
    draw = task_sampler(obs, sampling=sampling)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=lr, betas=(0.95, 0.999), weight_decay=weight_decay)

    def lr_lambda(step: int) -> float:
        if step < warmup:
            return (step + 1) / warmup
        return 0.5 * (1.0 + math.cos(math.pi * (step - warmup) / max(1, steps - warmup)))

    sched = torch.optim.lr_scheduler.LambdaLR(opt, lr_lambda)
    ema = copy.deepcopy(model).eval()
    ema_params = [p for p, q in zip(ema.parameters(), model.parameters()) if q.requires_grad]
    for p in ema.parameters():
        p.requires_grad_(False)
    history: list[dict] = []
    running = torch.zeros((), device=device)
    for step in range(steps):
        idx = draw(batch_size)
        loss = model.loss(obs[idx], actions[idx])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        sched.step()
        with torch.no_grad():
            torch._foreach_lerp_(ema_params, [p.detach() for p in params], 1.0 - ema_decay(step))
        running += loss.detach()
        if (step + 1) % log_every == 0 or step + 1 == steps:
            k = log_every if (step + 1) % log_every == 0 else (step + 1) % log_every
            history.append({"step": step + 1, "loss": float(running.item() / k)})
            running.zero_()
    for b_ema, b in zip(ema.buffers(), model.buffers()):
        b_ema.copy_(b)
    return ema, history
