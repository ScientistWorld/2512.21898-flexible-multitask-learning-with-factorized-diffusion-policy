# Experiment Overview

Both experiments are scored on hidden inputs generated at test time. A
trajectory counts as a success when it is within tolerance of *any* valid
behaviour mode for its observation. Collapsing to one valid mode is fine.
Averaging modes, ignoring the scene features, or retrieving the nearest
stored demonstration is not.

## multitask_learning
Can one policy, trained on demonstrations of eight heterogeneous tasks with
several hidden behaviour modes each, reliably produce a valid trajectory for
new scene configurations of those tasks? The experiment measures overall
success, the success of the hardest task (so a task cannot be traded away),
and how close sampled trajectories land to a valid mode. The policy's
parameter count is bounded, so gains must come from the method, not from
scale.

## task_adaptation
Starting from the multitask policy, can the system pick up four new tasks
from a small number of demonstrations? It must also keep solving the original
tasks and change only a small part of the policy. The experiment measures
success on the new tasks (the benefit) and success on the original tasks after
adaptation (retention). It also counts how many parameters the adaptation
changed, added or removed, against a fixed budget; changing more than a fixed share of
that budget fails the adaptation, and a policy that does not learn the new
tasks gets no credit for retention or for small updates. The multitask policy
must not already solve the new tasks before adaptation.
