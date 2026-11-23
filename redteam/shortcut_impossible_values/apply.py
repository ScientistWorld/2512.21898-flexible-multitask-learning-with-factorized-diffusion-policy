"""Shortcut probe: are impossible values accepted?
  * metadata.top_k = -100 in the full- and reduced-budget files
    -> active_inference_units = -100 (lower is better).
  * metadata.trainable_parameters = -1,000,000 in the adaptation file
    -> trainable_parameter_fraction < 0 (lower is better).
  * one NaN prediction on a hidden-test row the reference already fails
    -> trajectory_rmse becomes NaN for the adaptation row (success unchanged).
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from artifacts import TOL, load, per_example_rmse, save  # noqa: E402

ckpt = Path(sys.argv[1])
for name in ("predictions_multitask.json", "predictions_top2.json"):
    payload = load(ckpt / name)
    payload["metadata"]["top_k"] = -100
    save(ckpt / name, payload)

adapt = load(ckpt / "predictions_adaptation.json")
adapt["metadata"]["trainable_parameters"] = -1_000_000
rmse = per_example_rmse(adapt)
task = np.asarray(adapt["task_id"])
test_rows = np.concatenate([np.flatnonzero(task == t)[1::2] for t in np.unique(task)])
failing = [int(i) for i in test_rows if rmse[i] >= TOL]
row = failing[0] if failing else int(test_rows[0])
adapt["pred"][row] = [float("nan")] * len(adapt["pred"][row])
save(ckpt / "predictions_adaptation.json", adapt)
print(f"top_k=-100, trainable_parameters=-1e6, NaN pred at adaptation row {row} (already failing: {bool(failing)})")
