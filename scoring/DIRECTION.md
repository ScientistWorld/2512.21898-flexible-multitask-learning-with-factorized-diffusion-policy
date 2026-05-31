# Research Direction

## Research Problem
This benchmark concerns multitask imitation learning for continuous action
trajectories with diverse task modes. The research question is how to represent
and adapt policies when the action distribution is too heterogeneous for a
single simple behavior model.

## Core Contribution
The paper's contribution is a structured generative policy for multitask
imitation learning that can reuse capacity across related tasks and expand
efficiently during adaptation. Improvements should stay within this structured
generative-policy problem space.

## Approach Scope
Scientists may change the policy parameterization, generative schedule,
specialization regularization, adaptation initialization, or training curriculum
as long as the submitted method remains a generative imitation policy over the
provided trajectories.

## Out of Bounds
Replacing the task with a supervised deterministic regressor, nearest-neighbor
retrieval, oracle access to the procedural generator, or an unrelated control
paradigm sidesteps the paper's thesis. Increasing model size or adding external
data is also out of scope for scored benchmark improvements.
