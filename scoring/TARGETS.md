# Evaluation Targets

Success means a sampled trajectory within RMSE 0.075 of a valid behaviour mode.
Every number is produced by the evaluator from trajectories that the
submitted predict entry point returns on generated inputs, and from the
checkpoint files. See `briefing/evaluation.md`.

## Primary: multitask_learning
One policy trained on the 8 pretraining tasks (paper Table I).
- **Benefit**: `success_rate` (higher), `worst_task_success_rate` (higher), `nearest_mode_rmse` (lower)
- **Constraint (hard)**: multitask checkpoint ≤ 450,000 tensor elements, and trained on the
  pretraining tasks only (≤ 10% success on the adaptation tasks before adaptation)
- **Run**: `bash scripts/reproduce.sh`, then `bash scripts/evaluate_train.sh` (dev) / `bash scripts/evaluate_test.sh` (hidden)

## Primary: task_adaptation
Adapt to 4 new tasks from 200 demonstrations each, plus a 5-per-task replay buffer
(paper Table II "+ New Module" vs "Full Parameter"; Table VIII retention).
- **Benefit**: `new_task_success_rate` (higher), `new_task_nearest_mode_rmse` (lower)
- **Constraint metrics**: `retained_success_rate` (higher: no forgetting of the pretraining tasks),
  `updated_parameter_fraction` (lower: limited updates, measured from the two checkpoints)
- **Constraint (hard)**: adapted checkpoint ≤ 558,000 tensor elements, and at most 167,400 of them new or
  changed; an adapted policy below 10% new-task success gets the worst retention and update values
- **Run**: as above

## Not scored
The paper's partial reconstruction (top-2 components, Table VI) is not a scored
target. Its constraint, active inference compute, cannot be verified from a
method's outputs. `method/predict.py --top-k` still implements it.
