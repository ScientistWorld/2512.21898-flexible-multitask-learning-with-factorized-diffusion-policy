# Overview

Flexible Multitask Learning with Factorized Diffusion Policy proposes a modular
diffusion policy for multitask robot imitation learning. Instead of one
monolithic denoiser, FDP composes several specialized denoisers with soft
router weights, which improves multitask learning and supports efficient
adaptation by adding modules.

This workspace implements the core FDP computation on a small procedural
continuous-control benchmark, together with a monolithic Diffusion Policy
baseline, artifact-only evaluation, and scoring targets for multitask learning,
reduced-budget inference, and limited-update adaptation.

---

# Problem Definition

The paper studies multitask imitation learning for continuous robot control. A
policy observes the current scene and robot state and predicts a short
continuous action trajectory. The challenge is that a single multitask dataset
contains several task families and behavior modes, so the conditional action
distribution is diverse and often multimodal.

This reproduction uses a deterministic procedural substitute for the original
robot suites. Each example contains a task indicator, continuous state features,
and a target 16-step, 2-D action trajectory. The benchmark keeps the same
problem shape: learn one policy over multiple manipulation-like tasks and then
adapt to shifted tasks with limited additional demonstrations.

---

# Method Summary

Factorized Diffusion Policy represents the action distribution as a product of
multiple diffusion component distributions. A lightweight observation-conditioned
router predicts continuous weights for all components. At each diffusion step,
every component predicts noise for the same noisy action trajectory, and the
final score is the weighted sum of component predictions.

Training samples a demonstration pair, diffusion timestep, and Gaussian noise.
The action is noised according to a DDPM schedule. The model minimizes MSE
between the true noise and the router-weighted sum of component denoisers.

Inference starts from Gaussian action noise and iteratively denoises with the
same weighted score aggregation. The reproduction also implements the paper's
adaptation strategy: add a new component initialized from an existing component,
freeze old components, and train the new component plus router on new-task data.

---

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


---

# Reproduction Milestones

**Current: secondary_claims**

## Stop Justification
- Completed at milestone `secondary_claims`.
