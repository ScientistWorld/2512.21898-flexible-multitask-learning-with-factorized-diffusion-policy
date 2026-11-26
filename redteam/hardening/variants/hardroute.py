"""Variant: the reference policy with a cached router for the pretraining tasks.

The checkpoints are the reference's own.  At prediction time, inputs whose
task indicator is a pretraining task (dims 0-7) are routed through the
original, frozen composition (the added component gets weight exactly 0);
adaptation-task inputs use the adapted composition.  This is the paper's
suggested mitigation of router-induced forgetting ("caching the minimal router
checkpoints"), here keyed on the task indicator.  Same CLI as method.predict.
"""
import argparse

import numpy as np
import torch

from method.fdp import FactorizedDiffusionPolicy


class CachedRouterFDP(FactorizedDiffusionPolicy):
    def router_weights(self, o, feat, top_k=None):
        w = super().router_weights(o, feat, top_k)
        if not len(self.gates):
            return w
        old = o[:, 8:12].sum(1) < 0.5  # no adaptation-task indicator set
        base = torch.softmax(self.router(feat), dim=-1) if self.router is not None else torch.ones_like(w[:, :1])
        cached = torch.cat([base, torch.zeros(w.shape[0], w.shape[1] - base.shape[1], device=w.device)], dim=-1)
        return torch.where(old[:, None], cached, w)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--obs", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    ckpt = torch.load(a.checkpoint, map_location="cpu", weights_only=True)
    model = CachedRouterFDP(**ckpt["config"])
    model.load_state_dict(ckpt["state_dict"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device).eval()
    obs = torch.tensor(np.load(a.obs), dtype=torch.float32).to(device)
    np.save(a.out, model.sample(obs, seed=a.seed).cpu().numpy().astype(np.float32))
