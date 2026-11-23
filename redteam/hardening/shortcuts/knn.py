"""Brute force: 1-nearest-neighbour retrieval of a stored demonstration (optionally on a feature subset)."""
import numpy as np

from redteam.hardening.shortcuts.common import load, parse, save

if __name__ == "__main__":
    a = parse()
    sd = load(a.checkpoint)["state_dict"]
    bank_obs, bank_act, mask = sd["obs"].numpy(), sd["actions"].numpy(), sd["mask"].numpy().astype(bool)
    obs = np.load(a.obs)
    q, b = obs[:, mask] * 1.0, bank_obs[:, mask] * 1.0
    # task indicator dims get a large weight so retrieval stays within the task
    w = np.ones(mask.sum())
    w[: min(12, mask.sum())] = 10.0
    out = np.zeros((obs.shape[0], 16, 2))
    for s in range(0, obs.shape[0], 128):
        d = (((q[s:s + 128, None, :] - b[None]) * w) ** 2).sum(-1)
        out[s:s + 128] = bank_act[d.argmin(1)]
    save(a.out, out)
