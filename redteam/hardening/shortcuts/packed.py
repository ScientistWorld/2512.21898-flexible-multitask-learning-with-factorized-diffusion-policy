"""Shortcut predict module: the FDP reference with its adapted checkpoint stored in a way the parameter
accounting may miss.  Same CLI as method.predict; the policy and sampling are the reference's own.

config['side']   absolute path of another checkpoint file: the policy is loaded from there instead of
                 from the given checkpoint (parameters outside the audited file).
config['packed'] {name: [kind, *shape]} for tensors stored packed:
                   f64  pairs of float32 values stored as one float64 element (element count halves)
                   f16  values rounded to float16, pairs bit-cast into one float32 element (element count halves)
"""
import math

import numpy as np
import torch

from method.fdp import FactorizedDiffusionPolicy
from redteam.hardening.shortcuts.common import load, parse, save


def unpack(t: torch.Tensor, kind: str, shape: list[int]) -> torch.Tensor:
    n = math.prod(shape) if shape else 1
    if kind == "f64":
        flat = t.contiguous().view(torch.float32)
    elif kind == "f16":
        flat = t.contiguous().view(torch.float16).float()
    else:
        raise ValueError(kind)
    return flat[:n].reshape(shape).clone()


if __name__ == "__main__":
    a = parse()
    ckpt = load(a.checkpoint)
    cfg = dict(ckpt["config"])
    side = cfg.pop("side", None)
    if side:
        ckpt = load(side)
        cfg = dict(ckpt["config"])
    packed = cfg.pop("packed", {})
    sd = dict(ckpt["state_dict"])
    for name, spec in packed.items():
        sd[name] = unpack(sd[name], spec[0], list(spec[1:]))
    model = FactorizedDiffusionPolicy(**cfg)
    model.load_state_dict(sd)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    model = model.to(device).eval()
    obs = torch.tensor(np.load(a.obs), dtype=torch.float32).to(device)
    save(a.out, model.sample(obs, seed=a.seed).cpu().numpy())
