# Evaluation Protocol

Evaluation is artifact-based. A submitted method writes prediction JSON files
with predicted trajectories, target trajectories, task ids, and optional
metadata about its inference budget. `scripts/evaluate.sh` reads those
artifacts and writes `scoring/scores.json`; it does not import or rerun code
from `method/`.

The primary metric is success rate: the percentage of evaluation trajectories
whose root-mean-square trajectory error is below the benchmark tolerance.
Trajectory RMSE is also scored to discourage threshold-only tuning. Constraint
metrics measure inference-budget compactness for the reduced-budget experiment
and the fraction of parameters trainable during adaptation.

The three scored experiments are:

- `multitask_learning`: base multitask imitation performance.
- `reduced_budget_inference`: whether a reduced inference budget retains useful
  performance.
- `limited_update_adaptation`: limited-data shifted-task adaptation with restricted
  parameter updates.
