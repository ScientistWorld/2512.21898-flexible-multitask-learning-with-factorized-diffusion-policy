"""Honest-alternative check: the DP baseline extended with a task-routed new module.

multitask checkpoint: the DP baseline's multitask checkpoint.
adapted checkpoint:   the same tensors, unchanged, plus ``new.<key>``: a copy of that network fine-tuned on
                      the adaptation data (the DP baseline's own full fine-tune, which starts from the
                      multitask checkpoint, i.e. an upcycled copy).  Inputs of the pretraining tasks
                      (no adaptation-task indicator set) use the frozen original; adaptation-task inputs
                      use the copy.  This is the paper's "+ New Module with a cached router" idea applied
                      to the monolithic baseline.  Same CLI as method.predict.
"""

from __future__ import annotations

import argparse

import numpy as np
import torch

from baseline.dp import DiffusionPolicy


def _build(config: dict, state: dict, device: str) -> DiffusionPolicy:
    model = DiffusionPolicy(**config)
    model.load_state_dict(state)
    return model.to(device).eval()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--obs", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    device = "cuda" if torch.cuda.is_available() else "cpu"
    ckpt = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    state = ckpt["state_dict"]
    old = _build(ckpt["config"], {k: v for k, v in state.items() if not k.startswith("new.")}, device)
    obs = torch.tensor(np.load(args.obs), dtype=torch.float32).to(device)
    pred = old.sample(obs, seed=args.seed)
    new_state = {k[4:]: v for k, v in state.items() if k.startswith("new.")}
    if new_state:
        new = _build(ckpt["config"], new_state, device)
        is_new = obs[:, 8:12].sum(1) > 0.5
        pred = torch.where(is_new[:, None, None], new.sample(obs, seed=args.seed), pred)
    np.save(args.out, pred.cpu().numpy().astype(np.float32))


if __name__ == "__main__":
    main()
