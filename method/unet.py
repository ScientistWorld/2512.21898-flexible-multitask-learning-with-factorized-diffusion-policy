"""1-D temporal convolution U-Net denoiser with FiLM conditioning (Diffusion Policy style).

``GroupedCondUnet1D(groups=K)`` holds K fully independent U-Nets computed in
one pass with grouped convolutions (component c owns channel block c of every
layer), which is how the K diffusion components of the factorized policy are
evaluated efficiently.  ``groups=1`` is an ordinary single U-Net.
"""

from __future__ import annotations

import math

import torch
from torch import nn
from torch.nn import functional as F


class GroupedLinear(nn.Module):
    def __init__(self, groups: int, in_features: int, out_features: int):
        super().__init__()
        bound = 1.0 / math.sqrt(in_features)
        self.weight = nn.Parameter(torch.empty(groups, in_features, out_features).uniform_(-bound, bound))
        self.bias = nn.Parameter(torch.empty(groups, out_features).uniform_(-bound, bound))

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # x: (B, G, in)
        return torch.einsum("bgi,gio->bgo", x, self.weight) + self.bias


def sinusoidal_embedding(t: torch.Tensor, dim: int) -> torch.Tensor:
    half = dim // 2
    freqs = torch.exp(-math.log(10000.0) * torch.arange(half, device=t.device, dtype=torch.float32) / (half - 1))
    args = t.float()[:, None] * freqs[None, :]
    return torch.cat([args.sin(), args.cos()], dim=-1)


class Conv1dBlock(nn.Module):
    def __init__(self, groups: int, cin: int, cout: int, kernel: int, norm_groups: int = 8):
        super().__init__()
        self.conv = nn.Conv1d(groups * cin, groups * cout, kernel, padding=kernel // 2, groups=groups)
        self.norm = nn.GroupNorm(groups * norm_groups, groups * cout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return F.mish(self.norm(self.conv(x)))


class CondResBlock(nn.Module):
    def __init__(self, groups: int, cin: int, cout: int, cond_dim: int, kernel: int):
        super().__init__()
        self.groups, self.cout = groups, cout
        self.block1 = Conv1dBlock(groups, cin, cout, kernel)
        self.block2 = Conv1dBlock(groups, cout, cout, kernel)
        self.film = GroupedLinear(groups, cond_dim, 2 * cout)
        self.residual = nn.Conv1d(groups * cin, groups * cout, 1, groups=groups) if cin != cout else nn.Identity()

    def forward(self, x: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        b, _, length = x.shape
        out = self.block1(x).view(b, self.groups, self.cout, length)
        scale, bias = self.film(F.mish(cond)).chunk(2, dim=-1)
        out = (out * scale.unsqueeze(-1) + bias.unsqueeze(-1)).view(b, self.groups * self.cout, length)
        return self.block2(out) + self.residual(x)


def _group_cat(a: torch.Tensor, b: torch.Tensor, groups: int) -> torch.Tensor:
    n, _, length = a.shape
    return torch.cat([a.view(n, groups, -1, length), b.view(n, groups, -1, length)], dim=2).view(n, -1, length)


class GroupedCondUnet1D(nn.Module):
    def __init__(
        self,
        groups: int,
        action_dim: int,
        cond_feat_dim: int,
        down_dims: tuple[int, ...] = (32, 64),
        step_embed_dim: int = 32,
        kernel: int = 5,
    ):
        super().__init__()
        self.groups = groups
        self.action_dim = action_dim
        self.step_embed_dim = step_embed_dim
        self.step_mlp1 = GroupedLinear(groups, step_embed_dim, 4 * step_embed_dim)
        self.step_mlp2 = GroupedLinear(groups, 4 * step_embed_dim, step_embed_dim)
        cond_dim = step_embed_dim + cond_feat_dim
        dims = [action_dim, *down_dims]
        in_out = list(zip(dims[:-1], dims[1:]))
        self.down = nn.ModuleList()
        for i, (din, dout) in enumerate(in_out):
            last = i == len(in_out) - 1
            self.down.append(
                nn.ModuleList(
                    [
                        CondResBlock(groups, din, dout, cond_dim, kernel),
                        CondResBlock(groups, dout, dout, cond_dim, kernel),
                        nn.Conv1d(groups * dout, groups * dout, 3, 2, 1, groups=groups) if not last else nn.Identity(),
                    ]
                )
            )
        mid = dims[-1]
        self.mid = nn.ModuleList(
            [CondResBlock(groups, mid, mid, cond_dim, kernel), CondResBlock(groups, mid, mid, cond_dim, kernel)]
        )
        self.up = nn.ModuleList()
        for i, (din, dout) in enumerate(reversed(in_out[1:])):
            last = i == len(in_out) - 1
            self.up.append(
                nn.ModuleList(
                    [
                        CondResBlock(groups, 2 * dout, din, cond_dim, kernel),
                        CondResBlock(groups, din, din, cond_dim, kernel),
                        nn.ConvTranspose1d(groups * din, groups * din, 4, 2, 1, groups=groups)
                        if not last
                        else nn.Identity(),
                    ]
                )
            )
        start = down_dims[0]
        self.final_block = Conv1dBlock(groups, start, start, kernel)
        self.final_conv = nn.Conv1d(groups * start, groups * action_dim, 1, groups=groups)

    def forward(self, x: torch.Tensor, t: torch.Tensor, cond_feat: torch.Tensor) -> torch.Tensor:
        """x: (B, H, A) noisy actions, t: (B,) steps, cond_feat: (B, F). Returns (B, G, H, A)."""
        b, horizon, _ = x.shape
        g = self.groups
        emb = sinusoidal_embedding(t, self.step_embed_dim)[:, None, :].expand(b, g, -1)
        emb = self.step_mlp2(F.mish(self.step_mlp1(emb)))
        cond = torch.cat([emb, cond_feat[:, None, :].expand(b, g, -1)], dim=-1)
        h = x.transpose(1, 2).repeat(1, g, 1)  # (B, G*A, H)
        skips = []
        for res1, res2, down in self.down:
            h = res2(res1(h, cond), cond)
            skips.append(h)
            h = down(h)
        for block in self.mid:
            h = block(h, cond)
        for res1, res2, up in self.up:
            h = _group_cat(h, skips.pop(), g)
            h = res2(res1(h, cond), cond)
            h = up(h)
        h = self.final_conv(self.final_block(h))
        return h.view(b, g, self.action_dim, horizon).transpose(2, 3)


def extract_component(bank: GroupedCondUnet1D, index: int, target: GroupedCondUnet1D) -> None:
    """Copy component ``index`` of a grouped bank into a single-component bank (upcycling)."""
    src = dict(bank.named_parameters())
    with torch.no_grad():
        for name, param in target.named_parameters():
            full = src[name]
            param.copy_(full.reshape(bank.groups, *param.shape)[index])
