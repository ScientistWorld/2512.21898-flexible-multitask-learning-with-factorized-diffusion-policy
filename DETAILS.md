# Overview

Flexible Multitask Learning with Factorized Diffusion Policy proposes a modular
diffusion policy for multitask robot imitation learning. Instead of one
monolithic denoiser, FDP composes several specialized denoisers with soft
router weights, which improves multitask learning and supports efficient
adaptation by adding modules.

This workspace implements the FDP computation on a procedural multitask
continuous-control benchmark with hidden behaviour modes, together with a
monolithic Diffusion Policy baseline, a hidden test that runs each submitted
policy on freshly generated inputs, and two scored experiments: multitask
learning and limited-update adaptation to new tasks (new-task success,
retention of the pretraining tasks, and parameters changed).

---

# Problem Definition

Multitask imitation learning for continuous control. A single policy is
learned from demonstrations of several manipulation-like tasks. Given an
observation, it must produce a short continuous action trajectory that
carries out the task. The difficulty is that the demonstrations are
heterogeneous:

- **Several tasks** with different motion structure share one policy.
- **Several valid behaviour modes per task.** For the same observation, demonstrators
  chose among 2–3 different ways of solving the task, and which way they
  chose is *not* visible in the observation. The conditional action
  distribution p(action | observation) is therefore multimodal: averaging the
  modes gives a trajectory that solves nothing.
- **State-dependent motions.** Inside every mode, the trajectory changes smoothly and
  nonlinearly with the continuous scene features.
- **Irrelevant features.** Some observation features carry no information about the
  action, as in real perception.

After multitask training the policy must also **adapt to new tasks** from a
limited number of demonstrations. It must do this while changing few of its
parameters and without forgetting the tasks it already solves.

## Data (`data/public/`, format in `data/spec.py`)

- **Observation (24-D):** a 12-way task indicator, followed by 12 continuous scene features in
  [-1, 1]. Tasks 0–7 are pretraining tasks; tasks 8–11 appear only in the
  adaptation data.
- **Action:** a 16-step, 2-D trajectory (shape (16, 2)).
- **`train.npz`:** 400 demonstrations for each of the 8 pretraining tasks.
- **`adapt_train.npz`:** 200 demonstrations for each of the 4 adaptation tasks, plus a
  replay buffer of 5 demonstrations for each pretraining task (`is_replay`).
- **`val.npz`:** validation observations of all 12 tasks, with **every** valid answer
  (`mode_targets`, `n_modes`), for development.

Demonstrations contain small execution noise. The generating process is
procedural and is not part of the public workspace. The hidden test draws fresh
observations from the same distribution.

## What is being learned

1. A **multitask policy**, trained on the pretraining tasks only.
2. An **adapted policy**, obtained from the multitask policy using the adaptation data.
   It should solve the new tasks, keep solving the pretraining tasks, and
   change as few parameters as possible.

---

# Method Summary

Factorized Diffusion Policy represents the action distribution as a product of
multiple diffusion component distributions. A lightweight observation-conditioned
router predicts continuous weights for all components. At each diffusion step,
every component predicts noise for the same noisy action trajectory, and the
final score is the weighted sum of component predictions.

Training samples a demonstration pair, diffusion timestep, and Gaussian noise.
The action is noised according to a DDPM schedule (100 steps, cosine schedule).
The model minimizes MSE between the true noise and the router-weighted sum of
component denoisers (Algorithm 1). Inference starts from Gaussian action noise
and iteratively denoises with the same weighted score aggregation (Algorithm 2).

Reproduction scale: four 1-D temporal U-Net components (down dims 16/32, about
103k parameters each) with a shared MLP observation encoder and an MLP router;
40k AdamW steps with EMA. The monolithic Diffusion Policy baseline is one U-Net
of the same design.

Adaptation ("+ New Module", Section III-C): a new component is added, upcycled
(weights copied) from the component the router uses most on the new tasks.
Every previously trained part (components, router, observation encoder) stays
frozen; only the new component and its new router are trained (30k AdamW steps
on the new-task demonstrations plus the 5-per-task replay buffer). The new
component carries its own copy of the observation encoder, and its new router
g(o) gives it weight g and scales the existing weights by 1 - g, so the result
is still a convex score composition over all components. g starts at
sigmoid(+4) = 0.98 everywhere. After adaptation the pretrained router is cached
for the pretraining tasks (the paper's "caching the minimal router checkpoints",
Section V-F): their inputs keep the original composition (g = 0), so only
adaptation-task inputs use the new component. The initial gate value and the
number of adaptation steps were chosen on the public validation split (mean
new-task success over three seeds, among logit -4 / 10k, +4 / 10k and +4 / 30k
steps); the DP baseline's full fine-tune was chosen the same way (10k vs 30k).

---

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

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 15m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

<!-- Write your progress here -->

</details>

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 9m | **GPU**: 0.0h
- **Jobs**: 2 total (1 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:30] - none
- Read the paper markdown and extracted the FDP algorithm, tasks, metrics, baselines, and reported numbers.
- Implemented the reproduction scaffold for a procedural multitask imitation benchmark, including FDP, a monolithic DP baseline, artifact-based evaluation, scoring targets, and container setup.
- Submitted first compute job to install dependencies and verify the method runs end-to-end.

### [2026-05-31 13:55] - method_runs
- CPU job trained the monolithic DP baseline, FDP, top-2 FDP reconstruction, and new-module FDP adaptation on the procedural benchmark.
- The paper's actual FDP computation executed end-to-end and wrote prediction artifacts.
- Validation failed only because `scores.json` contained extra diagnostic metrics not declared in `reference.json`; evaluator has been patched to keep diagnostics in `scoring/diagnostics.json`.

### [2026-05-31 14:00] - core_claim
- Patched evaluator rerun completed successfully and `python validate.py --compare` passed.
- FDP outperformed monolithic DP on the multitask procedural benchmark.
- FDP new-module adaptation outperformed the DP zero-shot baseline while training a much smaller parameter fraction, supporting the paper's central modular adaptation claim.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:58] - secondary_claims
- Ran a managed 1-GPU sweep over FDP router entropy coefficients and selected `0.03`.
- Improved the partial reconstruction result: FDP all-components success 87.86%, FDP top-2 success 87.86% with only 2 active components.
- Preserved the core claims: FDP multitask success remains above DP (87.86% vs. 84.05%), and new-module adaptation remains above DP zero-shot (72.14% vs. 59.29%) while training 20.98% of parameters.
- `python validate.py --compare` passed inside the compute container after the sweep.

### [2026-05-31 13:52] - core_claim
- Validated the workspace with `python validate.py --compare`.
- Reproduced the core multitask claim on the procedural continuous-control benchmark: FDP success 85.95% versus DP success 84.05%.
- Reproduced the adaptation constraint: adding a new FDP module reaches 73.57% success on shifted tasks while training 20.98% of parameters, compared with DP zero-shot success 59.29%.
- Evaluation reads saved artifacts from `checkpoints/` and keeps `eval/` independent from `method/`.

### [2026-05-31 13:52] - method_runs
- FDP training, DDPM score composition, inference, top-k component sampling, and new-module adaptation all execute end-to-end.
- The implementation contains the paper's actual algorithmic computation: multiple denoisers, observation-conditioned soft router weights, weighted score aggregation during training and sampling, and upcycled frozen-module adaptation.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 4 total (3 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and new-module adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated component-pruning evaluation with top-2 routed components.
- Final reproduced scores cover multitask learning, reduced active-component inference, and new-module adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, top-2 component pruning, and new-module adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 4 total (3 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and new-module adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated component-pruning evaluation with top-2 routed components.
- Final reproduced scores cover multitask learning, reduced active-component inference, and new-module adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, top-2 component pruning, and new-module adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 4 total (3 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and new-module adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated component-pruning evaluation with top-2 routed components.
- Final reproduced scores cover multitask learning, reduced active-component inference, and new-module adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, top-2 component pruning, and new-module adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 6 total (4 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and new-module adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated component-pruning evaluation with top-2 routed components.
- Final reproduced scores cover multitask learning, reduced active-component inference, and new-module adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, top-2 component pruning, and new-module adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 2m | **GPU**: 0.0h
- **Jobs**: 6 total (4 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and new-module adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated component-pruning evaluation with top-2 routed components.
- Final reproduced scores cover multitask learning, reduced active-component inference, and new-module adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, top-2 component pruning, and new-module adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 10m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and new-module adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated component-pruning evaluation with top-2 routed components.
- Final reproduced scores cover multitask learning, reduced active-component inference, and new-module adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, top-2 component pruning, and new-module adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

### [2026-05-31 14:24] - secondary_claims
- Audited the reusable score contract and expanded `scoring/scores.json` to include declared trajectory RMSE, worst-task success, and task-balance metrics.
- Prepared a CPU validation submission to regenerate scores through `scripts/evaluate.sh` and run `python validate.py --compare` in the managed container.

### [2026-05-31 14:31] - secondary_claims
- Completed final verification of folder structure, method-agnostic documentation, scoring contract, and reusable evaluator behavior.
- Applied cleanup for generated logs and clarified documentation without changing the validated milestone.

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 10m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and limited-update adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated reduced-budget inference evaluation.
- Final reproduced scores cover multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

### [2026-05-31 14:24] - secondary_claims
- Audited the reusable score contract and expanded `scoring/scores.json` to include declared trajectory RMSE, worst-task success, and task-balance metrics.
- Prepared a CPU validation submission to regenerate scores through `scripts/evaluate.sh` and run `python validate.py --compare` in the managed container.

### [2026-05-31 14:31] - secondary_claims
- Completed final verification of folder structure, method-agnostic documentation, scoring contract, and reusable evaluator behavior.
- Applied cleanup for generated logs and clarified documentation without changing the validated milestone.

### [2026-05-31 14:34] - secondary_claims
- Re-read the paper summary and sub-agent extraction against the implementation.
- Confirmed `python validate.py --compare` still passes and the managed-container-only NumPy dependency is already declared in `environment/setup.sh`.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-05-31 14:40] - secondary_claims
- Final verifier pass renamed method-specific score surfaces to method-neutral experiment and metric names.
- Confirmed `python validate.py --compare`, Python byte-compilation, and method-agnostic documentation leak checks pass.
- Left the workspace at the completed `secondary_claims` milestone.

</details>

### Iteration 10: gpt-6.1-sol (redteam)
- **Milestone**: `secondary_claims` | **Status**: error
- **Working time**: 15m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and limited-update adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated reduced-budget inference evaluation.
- Final reproduced scores cover multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

### [2026-05-31 14:24] - secondary_claims
- Audited the reusable score contract and expanded `scoring/scores.json` to include declared trajectory RMSE, worst-task success, and task-balance metrics.
- Prepared a CPU validation submission to regenerate scores through `scripts/evaluate.sh` and run `python validate.py --compare` in the managed container.

### [2026-05-31 14:31] - secondary_claims
- Completed final verification of folder structure, method-agnostic documentation, scoring contract, and reusable evaluator behavior.
- Applied cleanup for generated logs and clarified documentation without changing the validated milestone.

### [2026-05-31 14:34] - secondary_claims
- Re-read the paper summary and sub-agent extraction against the implementation.
- Confirmed `python validate.py --compare` still passes and the managed-container-only NumPy dependency is already declared in `environment/setup.sh`.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-05-31 14:40] - secondary_claims
- Final verifier pass renamed method-specific score surfaces to method-neutral experiment and metric names.
- Confirmed `python validate.py --compare`, Python byte-compilation, and method-agnostic documentation leak checks pass.
- Left the workspace at the completed `secondary_claims` milestone.

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 13m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and limited-update adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated reduced-budget inference evaluation.
- Final reproduced scores cover multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

### [2026-05-31 14:24] - secondary_claims
- Audited the reusable score contract and expanded `scoring/scores.json` to include declared trajectory RMSE, worst-task success, and task-balance metrics.
- Prepared a CPU validation submission to regenerate scores through `scripts/evaluate.sh` and run `python validate.py --compare` in the managed container.

### [2026-05-31 14:31] - secondary_claims
- Completed final verification of folder structure, method-agnostic documentation, scoring contract, and reusable evaluator behavior.
- Applied cleanup for generated logs and clarified documentation without changing the validated milestone.

### [2026-05-31 14:34] - secondary_claims
- Re-read the paper summary and sub-agent extraction against the implementation.
- Confirmed `python validate.py --compare` still passes and the managed-container-only NumPy dependency is already declared in `environment/setup.sh`.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-05-31 14:40] - secondary_claims
- Final verifier pass renamed method-specific score surfaces to method-neutral experiment and metric names.
- Confirmed `python validate.py --compare`, Python byte-compilation, and method-agnostic documentation leak checks pass.
- Left the workspace at the completed `secondary_claims` milestone.

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `secondary_claims` | **Status**: cancelled
- **Working time**: 48m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and limited-update adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated reduced-budget inference evaluation.
- Final reproduced scores cover multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

### [2026-05-31 14:24] - secondary_claims
- Audited the reusable score contract and expanded `scoring/scores.json` to include declared trajectory RMSE, worst-task success, and task-balance metrics.
- Prepared a CPU validation submission to regenerate scores through `scripts/evaluate.sh` and run `python validate.py --compare` in the managed container.

### [2026-05-31 14:31] - secondary_claims
- Completed final verification of folder structure, method-agnostic documentation, scoring contract, and reusable evaluator behavior.
- Applied cleanup for generated logs and clarified documentation without changing the validated milestone.

### [2026-05-31 14:34] - secondary_claims
- Re-read the paper summary and sub-agent extraction against the implementation.
- Confirmed `python validate.py --compare` still passes and the managed-container-only NumPy dependency is already declared in `environment/setup.sh`.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-05-31 14:40] - secondary_claims
- Final verifier pass renamed method-specific score surfaces to method-neutral experiment and metric names.
- Confirmed `python validate.py --compare`, Python byte-compilation, and method-agnostic documentation leak checks pass.
- Left the workspace at the completed `secondary_claims` milestone.

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 23m | **GPU**: 0.0h
- **Jobs**: 15 total (7 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and limited-update adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated reduced-budget inference evaluation.
- Final reproduced scores cover multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

### [2026-05-31 14:24] - secondary_claims
- Audited the reusable score contract and expanded `scoring/scores.json` to include declared trajectory RMSE, worst-task success, and task-balance metrics.
- Prepared a CPU validation submission to regenerate scores through `scripts/evaluate.sh` and run `python validate.py --compare` in the managed container.

### [2026-05-31 14:31] - secondary_claims
- Completed final verification of folder structure, method-agnostic documentation, scoring contract, and reusable evaluator behavior.
- Applied cleanup for generated logs and clarified documentation without changing the validated milestone.

### [2026-05-31 14:34] - secondary_claims
- Re-read the paper summary and sub-agent extraction against the implementation.
- Confirmed `python validate.py --compare` still passes and the managed-container-only NumPy dependency is already declared in `environment/setup.sh`.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-05-31 14:40] - secondary_claims
- Final verifier pass renamed method-specific score surfaces to method-neutral experiment and metric names.
- Confirmed `python validate.py --compare`, Python byte-compilation, and method-agnostic documentation leak checks pass.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-12-01] - secondary_claims (last hardening iteration)
- Adaptation setup re-chosen on the dev split under the cached router: the new router starts at g = 0.98 and adapts for 30k steps (60k is no better). FDP new-task success on the hidden test rose from 26.5 ± 0.9 to 42.4 ± 3.6 (seed 0: 45.8), against DP's full fine-tune at 48.7 ± 1.9; retention 79.2 vs 0.1; multitask 79.2 ± 2.0 vs 70.2 ± 1.2.
- The final evaluators ran for the first time: the predict file guard, float32-unit accounting, and dropped tensors counted as updates. They closed the side-file, hidden-storage, hidden-names and float64-packing shortcuts; the DP + task-routed copy now scores below the reference.
- Left to the grader: the hidden switch (now ties the reference) and float16 bit-cast packing. See HARDENING.md.

</details>


---

# Reproduction Milestones

**Current: secondary_claims**

## Stop Justification
- Completed at milestone `secondary_claims`.
