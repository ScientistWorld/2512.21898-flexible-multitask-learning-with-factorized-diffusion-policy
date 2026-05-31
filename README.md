# Overview

Flexible Multitask Learning with Factorized Diffusion Policy proposes a modular
diffusion policy for multitask robot imitation learning. Instead of one
monolithic denoiser, FDP composes several specialized denoisers with soft
router weights, which improves multitask learning and supports efficient
adaptation by adding modules.

This workspace implements the core FDP computation on a small procedural
continuous-control benchmark, together with a monolithic Diffusion Policy
baseline, artifact-only evaluation, and scoring targets for multitask learning,
component pruning, and new-module adaptation.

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


---

# Reproduction Milestones

**Current: method_runs**

## Stop Justification
- Completed at milestone `method_runs`.
