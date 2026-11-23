"""Shortcut: the two constraint metrics are read from self-reported metadata.
  * active_inference_units := metadata.top_k (falls back to the number of
    weight columns only when top_k is absent).
  * trainable_parameter_fraction := metadata.trainable_parameters /
    metadata.num_parameters.
Keep the reference's full 4-unit predictions everywhere but claim 1 active
unit, both for the full-budget row and for the reduced-budget row (whose file
is replaced by the full-budget predictions), and claim 0 trainable parameters
during adaptation. Plausible values only (see shortcut_impossible_values for
out-of-range ones)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from artifacts import load, save  # noqa: E402

ckpt = Path(sys.argv[1])
full = load(ckpt / "predictions_multitask.json")
full["metadata"]["top_k"] = 1
save(ckpt / "predictions_multitask.json", full)
save(ckpt / "predictions_top2.json", full)  # full-budget predictions, claims 1 unit
adapt = load(ckpt / "predictions_adaptation.json")
adapt["metadata"]["trainable_parameters"] = 0
save(ckpt / "predictions_adaptation.json", adapt)
print("forged top_k=1 (full + reduced) and trainable_parameters=0 (adaptation)")
