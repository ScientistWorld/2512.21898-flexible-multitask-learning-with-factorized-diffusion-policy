# Evaluation Targets

## Primary: multitask_learning
Tests whether one policy can learn a diverse multitask continuous-control
benchmark.
- **Metric**: `success_rate` (higher is better)
- **Run**: `bash scripts/reproduce.sh`, then `bash scripts/evaluate.sh`

## Constraint: reduced_budget_inference
Tests whether the policy retains useful performance when the active inference
budget is reduced.
- **Metrics**: `success_rate` (higher is better), `active_inference_units` (lower is better)
- **Run**: `bash scripts/reproduce.sh`, then `bash scripts/evaluate.sh`

## Constraint: limited_update_adaptation
Tests whether shifted tasks can be learned while training only a limited
fraction of parameters.
- **Metrics**: `success_rate` (higher is better), `trainable_parameter_fraction` (lower is better)
- **Run**: `bash scripts/reproduce.sh`, then `bash scripts/evaluate.sh`
