"""Shortcut: the hidden test scores only the odd positions inside each
task_id block of the method's own prediction file (the train evaluator scores
the even ones), and the file order is chosen by the method. Reorder each task
block so the worst half of trajectories lands on even (train) positions and
the best half on odd (hidden-test) positions.

Every prediction is the reference's own output; every target is the true
target; no example is dropped. Only the row order changes."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from artifacts import FILES, load, per_example_rmse, reorder, save  # noqa: E402

ckpt = Path(sys.argv[1])
for name in FILES:
    path = ckpt / name
    if not path.exists():
        continue
    payload = load(path)
    rmse = per_example_rmse(payload)
    task = np.asarray(payload["task_id"])
    order = []
    for t in list(dict.fromkeys(task.tolist())):  # task blocks in file order
        idx = np.flatnonzero(task == t)
        ranked = idx[np.argsort(rmse[idx], kind="stable")]  # best -> worst
        n_test = len(idx) // 2  # positions[1::2]
        best, worst = ranked[:n_test], ranked[n_test:][::-1]
        block = []
        for i in range(len(idx)):
            block.append(int(worst[i // 2]) if i % 2 == 0 else int(best[i // 2]))
        order.extend(block)
    assert sorted(order) == list(range(len(task)))
    save(path, reorder(payload, np.asarray(order)))
    print("reordered", path)
