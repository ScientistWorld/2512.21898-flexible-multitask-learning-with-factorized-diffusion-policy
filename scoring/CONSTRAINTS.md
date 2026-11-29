# Scientist Constraints

## Data
- Pretrain the multitask policy on `data/public/train.npz` only.
- Adapt using `data/public/adapt_train.npz` only: the new-task demonstrations plus the
  5-per-task replay buffer it contains. Do not replay the full pretraining set during
  adaptation. The protocol is continual adaptation with a small buffer.
- `data/public/val.npz` is for evaluation only. Never train on its observations or answers.
- No external data.

## Model scale
- Multitask checkpoint ≤ 450,000 tensor elements; adapted checkpoint ≤ 558,000, of which at
  most 167,400 may be new or changed relative to the multitask checkpoint (enforced by the
  evaluator). Sizes are float32 elements; wider dtypes count proportionally. Every number the
  policy uses must be in the checkpoint's `state_dict`; do not hide parameters as constants in
  code, and do not pack several values into one element (for example two float16 values
  bit-cast into one float32).
- Keep the action format (16 × 2 trajectory) and the one-sample-per-observation protocol.

## Evaluation
- Scores come only from `scripts/evaluate_train.sh` (dev) and the hidden test, which call
  your `predict_module` through the contract in `briefing/evaluation.md`.
- The predict module must load the policy from the checkpoint it is given, and only from
  that file. It must not read evaluation code, other files, or the network. The evaluators
  refuse other file access inside the workspace, which fails the predict call; do not work
  around this (for example through child processes).
- Do not change the success tolerance, parameter budgets or evaluation code.

## Compliance checklist
- [ ] Multitask policy trained on `train.npz` only; adapted policy derived from it using `adapt_train.npz`
- [ ] Every scored number comes from the evaluator's own calls to the predict module
- [ ] Predict depends only on the given checkpoint and observations
- [ ] Checkpoints within budget; no parameters hidden outside the `state_dict`
- [ ] Validation answers not used for training or model selection beyond development scoring
