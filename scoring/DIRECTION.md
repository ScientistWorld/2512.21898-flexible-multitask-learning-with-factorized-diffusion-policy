# Research Direction

## Research problem
Multitask imitation learning when the demonstrated action distribution is
heterogeneous across tasks and multimodal within a task. The modes are hidden
in the observation. A related problem is extending such a policy to new tasks
from little data, without forgetting the old ones and without retraining it.

## Core contribution
The paper's contribution is a structured generative policy. It splits the
multitask action distribution into reusable parts and is extended by adding
parts during adaptation. Improvements should stay within generative
imitation policies that sample action trajectories.

## Approach scope
In scope: the policy parameterisation and how its parts are combined,
conditioning, the noise schedule and sampler, the training recipe and
regularisation, how capacity is shared or added for new tasks, adaptation
initialisation, and which parameters to update. Anything that solves more
tasks within the parameter budgets and data rules is welcome.

## Out of bounds
- Retrieval of stored demonstrations, or hand-written or fitted copies of the data
  generator.
- Deterministic regressors that cannot sample a mode.
- Training on validation data, or on adaptation data before the multitask checkpoint.
- Replaying the full pretraining set during adaptation.
- Scaling past the parameter budgets.
- A predict module that reads anything other than its checkpoint and observations.
