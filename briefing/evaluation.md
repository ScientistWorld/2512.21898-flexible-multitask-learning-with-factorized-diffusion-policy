# Evaluation Protocol

Evaluation is artifact-based. Training scripts write prediction JSON files with
predicted trajectories, target trajectories, task ids, and optional routing
metadata. `scripts/evaluate.sh` reads those artifacts and writes
`scoring/scores.json`; it does not import or rerun code from `method/`.

The primary metric is success rate: the percentage of evaluation trajectories
whose root-mean-square trajectory error is below the benchmark tolerance.
Trajectory RMSE is reported as a diagnostic. Constraint metrics include the
number of active components for the pruning experiment and the fraction of
parameters trainable during adaptation.

The three scored experiments are:

- `multitask_learning`: base multitask imitation performance.
- `component_pruning`: whether using only the top two routed components retains
  useful performance while reducing active components.
- `new_module_adaptation`: limited-data shifted-task adaptation.
