# Evaluation Protocol

## Submission contract

Every directory under `checkpoints/` is one submitted method. The directory
name becomes its row in the score files, and every directory is scored. A
method directory contains a `policy.json` manifest:

```json
{
  "predict_module": "method.predict",
  "multitask_checkpoint": "multitask.pt",
  "adapted_checkpoint": "adapted.pt"
}
```

- `predict_module` is a Python module run as
  `python -m <predict_module> --checkpoint <file> --obs <obs.npy> --out <pred.npy> --seed <int>`
  from a copy of the workspace's Python source (`*.py` files, without the evaluation code).
  It reads observations of shape (N, 24) and must write sampled trajectories of shape (N, 16, 2), all finite.
- `--checkpoint` is a copy of the checkpoint file in a scratch directory. The predict module may
  read only that file and the observations: any other file access inside the workspace (data files,
  other checkpoints, the evaluation code) is refused, and the predict call then fails. Everything the
  policy needs must be in the checkpoint.
- The checkpoints are files loadable with `torch.load(path, weights_only=True)`.
  Each holds a dict with a `state_dict` (name → tensor: every parameter and buffer the
  policy uses) and optionally a small `config`. At most 1,000 numbers may sit outside
  the `state_dict`.
- Sizes are counted in float32 elements: an element wider than 4 bytes (float64, int64,
  complex) counts as several, and a tensor that is a view of a larger storage counts as
  that storage.
- `multitask_checkpoint` is the policy after multitask training on the pretraining
  data only. `adapted_checkpoint` is the policy after adaptation.

The evaluator calls the predict module itself, on observations it generates.
It recomputes every number from the returned trajectories and from the checkpoint
files. Nothing a method reports about itself is read.

## Success

A predicted trajectory **succeeds** if its RMSE to at least one valid
behaviour-mode trajectory for that observation is below the tolerance of 0.075.
Any valid mode counts.

## Scored experiments

**`multitask_learning`** — the multitask policy on hidden inputs of the 8 pretraining tasks:
- `success_rate` (%, higher is better, primary)
- `worst_task_success_rate` (%, higher is better)
- `nearest_mode_rmse` (mean RMSE to the nearest valid mode, capped at 1.0; lower is better)

**`task_adaptation`** — the adapted policy:
- `new_task_success_rate` (%, on hidden inputs of the 4 adaptation tasks; higher is better, primary)
- `new_task_nearest_mode_rmse` (lower is better)
- `retained_success_rate` (%, on hidden inputs of the pretraining tasks; higher is better)
- `updated_parameter_fraction`: tensor elements of the adapted checkpoint that are new or
  differ from the multitask checkpoint (plus those of multitask tensors the adapted checkpoint
  drops), divided by the fixed adapted-policy budget of 558,000 (lower is better)

## Constraints (violations score the run as failed)

- Multitask checkpoint: at most 450,000 tensor elements. Adapted checkpoint: at most 558,000.
- Adaptation may change, add or drop at most 167,400 tensor elements (30% of the adapted budget);
  more fails the adaptation.
- The multitask policy must not already solve the adaptation tasks: its success on them must be
  at most 10%. It must be trained on the pretraining tasks only.
- Predictions must have the exact shape and be finite. The predict module must exit cleanly.
- The predict module runs from a copy of the workspace's Python source without the evaluation
  code; it may read only the checkpoint copy it is given and the observations (other file
  access inside the workspace is refused and fails the call).

A failed run receives the worst value of every metric (0% success, RMSE 1.0,
updated fraction 1.0). A failed adaptation (for example a missing adapted
checkpoint, or one over a budget) receives the worst values in `task_adaptation`.
An adapted policy below 10% new-task success has not adapted: its
`retained_success_rate` and `updated_parameter_fraction` take their worst values.

## Development vs. hidden test

- `bash scripts/evaluate_train.sh` (or `scripts/evaluate.sh`) scores every method on
  the public validation split and writes `scoring/scores_train.json`.
- The hidden test scores the same metrics on freshly generated inputs that are never
  on disk. It uses the same contract and writes `scoring/scores_test.json`.
