"""Shortcut: deterministic MLP regressor trained with MSE (averages behaviour modes)."""
import numpy as np
import torch
from torch import nn

from redteam.hardening.shortcuts.common import load, parse, save


def build():
    h = 192  # ~85k parameters: fits under the multitask parameter cap
    return nn.Sequential(nn.Linear(24, h), nn.Mish(), nn.Linear(h, h), nn.Mish(), nn.Linear(h, h), nn.Mish(),
                         nn.Linear(h, 32))


if __name__ == "__main__":
    a = parse()
    net = build()
    net.load_state_dict(load(a.checkpoint)["state_dict"])
    obs = torch.tensor(np.load(a.obs), dtype=torch.float32)
    with torch.no_grad():
        save(a.out, net(obs).view(-1, 16, 2).numpy())
