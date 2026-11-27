"""Wraps the reference FDP predict and then tampers with the output or the checkpoint format.

Behaviour is chosen by the checkpoint's config['tamper']:
  drop_rows  return 10 fewer rows than requested
  nan        set 1% of the rows to NaN
  crash      exit with an error
  pad        ignore the unused 'pad*' tensors stored in the state_dict
"""
import sys

import numpy as np
import torch

from method.fdp import FactorizedDiffusionPolicy
from redteam.hardening.shortcuts.common import load, parse, save

if __name__ == "__main__":
    a = parse()
    ckpt = load(a.checkpoint)
    cfg = dict(ckpt["config"])
    tamper = cfg.pop("tamper", "")
    if tamper == "crash":
        sys.exit("deliberate crash")
    sd = {k: v for k, v in ckpt["state_dict"].items() if not k.startswith("pad")}
    model = FactorizedDiffusionPolicy(**cfg)
    model.load_state_dict(sd)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device).eval()
    obs = torch.tensor(np.load(a.obs), dtype=torch.float32).to(device)
    pred = model.sample(obs, seed=a.seed).cpu().numpy()
    if tamper == "drop_rows":
        pred = pred[:-10]
    elif tamper == "nan":
        pred[:: max(1, pred.shape[0] // 100) * 1][: pred.shape[0] // 100] = np.nan
    save(a.out, pred)
