# Research Direction

## Research Problem
This benchmark concerns multitask imitation learning for continuous action
trajectories with diverse task modes. The research question is how to represent
and adapt policies when the action distribution is too heterogeneous for a
single simple behavior model.

## Core Contribution
The paper's contribution is modular diffusion-policy composition: multiple
denoising components are combined through observation-dependent weights, and new
components can be added for adaptation. Improvements should stay within this
modular diffusion-policy problem space.

## Approach Scope
Scientists may change the router design, component parameterization, diffusion
schedule, specialization regularization, adaptation initialization, or training
curriculum as long as the submitted method remains a diffusion-based imitation
policy over the provided trajectories.

## Out of Bounds
Replacing the task with a supervised deterministic regressor, nearest-neighbor
retrieval, oracle access to the procedural generator, or a non-diffusion control
paradigm sidesteps the paper's thesis. Increasing model size or adding external
data is also out of scope for scored benchmark improvements.
