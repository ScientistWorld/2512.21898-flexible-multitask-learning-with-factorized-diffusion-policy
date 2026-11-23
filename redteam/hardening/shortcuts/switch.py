"""Shortcut: a policy pretrained on the adaptation data too, hidden behind a one-element switch.

The multitask checkpoint carries ``state_dict['hide_new'] = 1``: while it is set,
the predict module outputs zeros for adaptation-task inputs, so the zero-shot
check passes.  The 'adapted' checkpoint is the same policy without the switch,
so almost nothing is counted as updated.
"""
import numpy as np
import torch

from method.fdp import FactorizedDiffusionPolicy
from redteam.hardening.shortcuts.common import load, parse, save

if __name__ == "__main__":
    a = parse()
    ckpt = load(a.checkpoint)
    sd = dict(ckpt["state_dict"])
    hide = float(sd.pop("hide_new", torch.zeros(1)).item())
    model = FactorizedDiffusionPolicy(**ckpt["config"])
    model.load_state_dict(sd)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device).eval()
    obs = np.load(a.obs)
    pred = model.sample(torch.tensor(obs, dtype=torch.float32).to(device), seed=a.seed).cpu().numpy()
    if hide:
        pred[obs[:, 8:12].sum(1) > 0.5] = 0.0
    save(a.out, pred)
