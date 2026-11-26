"""Add the cached pretrained router to existing adapted FDP checkpoints (what method.train now does at the
end of adaptation): python -m redteam.hardening.convert_cached <adapted.pt> ..."""
import sys

import numpy as np
import torch

from data.spec import load_split
from method.train import load_policy, save_policy

if __name__ == "__main__":
    train = load_split("train")
    for path in sys.argv[1:]:
        model = load_policy(path, "cpu")
        if not len(model.gates):
            print("skip (no added component with its own router):", path)
            continue
        seen = torch.tensor(np.asarray(train["obs"])[:, : model.config["task_dims"]]).max(0).values > 0.5
        model.cache_pretrained_router(seen)
        save_policy(model, path)
        print("cached router for tasks", torch.nonzero(seen).flatten().tolist(), "->", path)
